"""Serviço de regras de negócio para entrega segura e honesta de áudios (US04)."""

import uuid
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings
from nheengatupi.core.exceptions import AuthorizationError, NotFoundError
from nheengatupi.modules.audio.models import AudioAsset
from nheengatupi.modules.audio.repository import AudioRepository
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.premium.service import PremiumService
from nheengatupi.shared.enums import ValidationStatus


@dataclass(frozen=True)
class AudioPlaybackInfo:
    """Estado seguro de reprodução para exibição na interface."""

    available: bool
    audio_id: uuid.UUID | None
    transcript_tupi: str
    mime_type: str | None
    speaker_or_source: str | None
    source_reference: str | None
    linguistic_variant: str | None
    is_demo_data: bool
    unavailable_reason: str | None


class AudioService:
    """Valida disponibilidade, caminho seguro e restrições éticas de áudios."""

    def __init__(self, db: Session, settings: Settings) -> None:
        self._db = db
        self._repo = AudioRepository(db)
        self._settings = settings

    def evaluate_audio_for_display(
        self,
        audio: AudioAsset | None,
        *,
        fallback_written_term: str,
    ) -> AudioPlaybackInfo:
        """Determina se o áudio pode ser reproduzido sem simular arquivo ausente ou não validado."""
        if audio is None:
            return AudioPlaybackInfo(
                available=False,
                audio_id=None,
                transcript_tupi=fallback_written_term,
                mime_type=None,
                speaker_or_source=None,
                source_reference=None,
                linguistic_variant=None,
                is_demo_data=False,
                unavailable_reason="Áudio de pronúncia ainda não disponível para esta palavra.",
            )

        is_validated = (
            audio.validation_status == ValidationStatus.VALIDADO and not audio.is_demo_data
        )
        is_allowed_demo = self._settings.enable_demo_content and audio.is_demo_data
        if not (is_validated or is_allowed_demo):
            return AudioPlaybackInfo(
                available=False,
                audio_id=None,
                transcript_tupi=audio.transcript_tupi or fallback_written_term,
                mime_type=None,
                speaker_or_source=None,
                source_reference=audio.source_reference,
                linguistic_variant=audio.linguistic_variant,
                is_demo_data=audio.is_demo_data,
                unavailable_reason=(
                    "Áudio em revisão editorial; a pronúncia ainda não foi validada para exibição."
                ),
            )

        resolved = self._resolve_safe_file_path(audio.file_path)
        if resolved is None:
            return AudioPlaybackInfo(
                available=False,
                audio_id=None,
                transcript_tupi=audio.transcript_tupi or fallback_written_term,
                mime_type=None,
                speaker_or_source=audio.speaker_or_source,
                source_reference=audio.source_reference,
                linguistic_variant=audio.linguistic_variant,
                is_demo_data=audio.is_demo_data,
                unavailable_reason="Arquivo de áudio indisponível no armazenamento no momento.",
            )

        return AudioPlaybackInfo(
            available=True,
            audio_id=audio.id,
            transcript_tupi=audio.transcript_tupi or fallback_written_term,
            mime_type=audio.mime_type,
            speaker_or_source=audio.speaker_or_source,
            source_reference=audio.source_reference,
            linguistic_variant=audio.linguistic_variant,
            is_demo_data=audio.is_demo_data,
            unavailable_reason=None,
        )

    def get_streamable_audio(
        self,
        audio_id: uuid.UUID,
        *,
        user: User | None = None,
    ) -> tuple[AudioAsset, Path]:
        """Retorna ativo validado e caminho físico verificado contra path traversal e Premium."""
        audio = self._repo.get_public_audio_by_id(
            audio_id,
            include_demo=self._settings.enable_demo_content,
        )
        if audio is None:
            raise NotFoundError("Áudio não disponível ou ainda não validado.")

        if self._repo.is_exclusively_premium(audio.id) and not PremiumService(
            self._db
        ).user_has_premium_access(user):
            raise AuthorizationError(
                "Este áudio pertence exclusivamente aos conteúdos Premium."
            )

        resolved = self._resolve_safe_file_path(audio.file_path)
        if resolved is None:
            raise NotFoundError("Arquivo de áudio não encontrado no servidor.")
        return audio, resolved

    def _resolve_safe_file_path(self, relative_path: str | None) -> Path | None:
        if not relative_path:
            return None
        base_dir = self._settings.audio_storage_dir.resolve()
        candidate = (base_dir / relative_path).resolve()
        try:
            candidate.relative_to(base_dir)
        except ValueError:
            return None
        if not candidate.is_file():
            return None
        return candidate
