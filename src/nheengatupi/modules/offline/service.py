"""Serviço de regras de negócio para estudo offline PWA e resolução de conflitos (US07)."""

import hashlib
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.exceptions import AuthorizationError, NotFoundError
from nheengatupi.modules.audio.service import AudioService
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.curation.models import ValidationStatus
from nheengatupi.modules.learning.models import Lesson, LessonStep, VocabularyWord
from nheengatupi.modules.offline.models import OfflinePackageLog
from nheengatupi.modules.offline.repository import OfflineRepository
from nheengatupi.modules.offline.schemas import (
    OfflineLogInput,
    OfflineSyncItem,
    OfflineSyncItemResult,
    OfflineSyncResponse,
)
from nheengatupi.modules.premium.service import PremiumService
from nheengatupi.modules.progress.models import LessonProgressStatus
from nheengatupi.modules.progress.repository import ProgressRepository
from nheengatupi.modules.progress.service import ProgressService
from nheengatupi.shared.mixins import utc_now

OFFLINE_PACKAGE_SCHEMA_VERSION = "1.0"


def _normalize_utc(dt: datetime) -> datetime:
    """Garante comparação segura entre timestamps com e sem fuso horário (SQLite/PostgreSQL)."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def compute_lesson_content_version(
    lesson: Lesson,
    steps: list[LessonStep],
    words: list[VocabularyWord],
) -> str:
    """Calcula hash determinístico do conteúdo validado para detecção de conflitos na sync."""
    parts = [
        f"lesson:{lesson.id}:{lesson.slug}:{lesson.updated_at.isoformat()}:{lesson.title}",
        *[
            f"step:{step.id}:{step.step_order}:{step.updated_at.isoformat()}:{step.title}"
            for step in steps
        ],
        *[
            f"word:{word.id}:{word.updated_at.isoformat()}:{word.word_tupi}"
            for word in words
        ],
    ]
    digest = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()
    return digest[:16]


@dataclass(frozen=True)
class OfflineLessonCatalogEntry:
    """Resumo de elegibilidade e estado de download de uma lição para a tela /offline."""

    lesson: Lesson
    content_version: str
    is_locked_premium: bool
    active_log: OfflinePackageLog | None


@dataclass(frozen=True)
class OfflineOverviewResult:
    """Dados completos da central de gerenciamento offline (US07)."""

    entries: list[OfflineLessonCatalogEntry]
    active_logs_by_lesson_id: dict[uuid.UUID, OfflinePackageLog]
    has_premium: bool


class OfflineService:
    """Empacota lições estritamente validadas (zero PII) e reconcilia progresso offline."""

    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self._db = db
        self._settings = settings or get_settings()
        self._repo = OfflineRepository(db)
        self._audio_service = AudioService(db=db, settings=self._settings)
        self._premium_service = PremiumService(db=db)
        self._progress_service = ProgressService(db=db, settings=self._settings)
        self._progress_repo = ProgressRepository(db)

    def _filter_validated_steps(self, lesson: Lesson) -> list[LessonStep]:
        include_demo = self._settings.enable_demo_content
        return [
            step
            for step in lesson.steps
            if step.validation_status == ValidationStatus.VALIDADO
            and (include_demo or not step.is_demo_data)
        ]

    def _filter_validated_words(self, lesson: Lesson) -> list[VocabularyWord]:
        include_demo = self._settings.enable_demo_content
        return [
            word
            for word in lesson.vocabulary_words
            if word.validation_status == ValidationStatus.VALIDADO
            and (include_demo or not word.is_demo_data)
        ]

    def _ensure_lesson_eligible_for_user(
        self,
        lesson: Lesson | None,
        *,
        user: User,
        has_premium: bool | None = None,
    ) -> Lesson:
        """Valida autenticidade, compatibilidade offline e autorização Premium."""
        if lesson is None:
            raise NotFoundError("A lição solicitada não está disponível para estudo offline.")

        include_demo = self._settings.enable_demo_content
        if lesson.validation_status != ValidationStatus.VALIDADO:
            raise AuthorizationError(
                "Apenas conteúdos com status VALIDADO podem ser baixados para estudo offline."
            )
        if lesson.is_demo_data and not include_demo:
            raise AuthorizationError(
                "Conteúdo demonstrativo não está habilitado para distribuição offline."
            )
        if not lesson.offline_compatible:
            raise AuthorizationError(
                "Esta lição não está marcada como compatível com armazenamento offline."
            )
        premium_ok = (
            has_premium
            if has_premium is not None
            else self._premium_service.user_has_premium_access(user)
        )
        if lesson.is_premium and not premium_ok:
            raise AuthorizationError(
                "Esta lição pertence aos conteúdos Premium. "
                "As lições gratuitas elegíveis continuam disponíveis para download."
            )
        return lesson

    def get_offline_overview(self, user: User) -> OfflineOverviewResult:
        """Lista lições elegíveis e registros atuais de pacotes do estudante."""
        include_demo = self._settings.enable_demo_content
        lessons = self._repo.list_eligible_lessons(include_demo=include_demo)
        logs = self._repo.list_active_logs_for_user(user.id)
        logs_by_lesson = {log.lesson_id: log for log in logs}
        has_premium = self._premium_service.user_has_premium_access(user)

        entries: list[OfflineLessonCatalogEntry] = []
        for lesson in lessons:
            steps = self._filter_validated_steps(lesson)
            words = self._filter_validated_words(lesson)
            version = compute_lesson_content_version(lesson, steps, words)
            entries.append(
                OfflineLessonCatalogEntry(
                    lesson=lesson,
                    content_version=version,
                    is_locked_premium=lesson.is_premium and not has_premium,
                    active_log=logs_by_lesson.get(lesson.id),
                )
            )
        return OfflineOverviewResult(
            entries=entries,
            active_logs_by_lesson_id=logs_by_lesson,
            has_premium=has_premium,
        )

    def build_lesson_package(self, lesson_id: uuid.UUID, *, user: User) -> dict[str, object]:
        """Monta pacote JSON validado e totalmente livre de PII (UE19) para cache local."""
        lesson = self._ensure_lesson_eligible_for_user(
            self._repo.get_lesson_with_contents(lesson_id),
            user=user,
        )
        steps = self._filter_validated_steps(lesson)
        words = self._filter_validated_words(lesson)
        content_version = compute_lesson_content_version(lesson, steps, words)

        audio_urls: list[str] = []
        serialized_steps: list[dict[str, object]] = []
        for step in steps:
            step_audio = self._audio_service.evaluate_audio_for_display(
                step.audio,
                fallback_written_term=step.tupi_term or step.title,
            )
            step_audio_url = (
                f"/audio/{step_audio.audio_id}/stream"
                if step_audio.available and step_audio.audio_id is not None
                else None
            )
            if step_audio_url and step_audio_url not in audio_urls:
                audio_urls.append(step_audio_url)
            serialized_steps.append(
                {
                    "id": str(step.id),
                    "step_order": step.step_order,
                    "title": step.title,
                    "content_body": step.content_body,
                    "tupi_term": step.tupi_term,
                    "portuguese_meaning": step.portuguese_meaning,
                    "source_reference": step.source_reference,
                    "usage_context": step.usage_context,
                    "linguistic_variant": step.linguistic_variant,
                    "validation_status": step.validation_status.value,
                    "audio_available": step_audio_url is not None,
                    "audio_url": step_audio_url,
                    "audio_notice": step_audio.unavailable_reason,
                }
            )

        serialized_vocab: list[dict[str, object]] = []
        for word in words:
            word_audio = self._audio_service.evaluate_audio_for_display(
                word.audio,
                fallback_written_term=word.word_tupi,
            )
            word_audio_url = (
                f"/audio/{word_audio.audio_id}/stream"
                if word_audio.available and word_audio.audio_id is not None
                else None
            )
            if word_audio_url and word_audio_url not in audio_urls:
                audio_urls.append(word_audio_url)
            serialized_vocab.append(
                {
                    "id": str(word.id),
                    "word_tupi": word.word_tupi,
                    "translation_pt": word.translation_pt,
                    "grammatical_note": word.grammatical_note,
                    "source_reference": word.source_reference,
                    "usage_context": word.usage_context,
                    "linguistic_variant": word.linguistic_variant,
                    "validation_status": word.validation_status.value,
                    "audio_available": word_audio_url is not None,
                    "audio_url": word_audio_url,
                    "audio_notice": word_audio.unavailable_reason,
                }
            )

        return {
            "schema_version": OFFLINE_PACKAGE_SCHEMA_VERSION,
            "lesson_id": str(lesson.id),
            "slug": lesson.slug,
            "title": lesson.title,
            "summary": lesson.summary,
            "category": lesson.category,
            "module_title": lesson.module.title if lesson.module else None,
            "content_version": content_version,
            "validation_status": lesson.validation_status.value,
            "is_demo_data": lesson.is_demo_data,
            "source_reference": lesson.source_reference,
            "usage_context": lesson.usage_context,
            "linguistic_variant": lesson.linguistic_variant,
            "generated_at": utc_now().isoformat(),
            "steps": serialized_steps,
            "vocabulary": serialized_vocab,
            "audio_urls": audio_urls,
        }

    def record_download_success(self, user: User, payload: OfflineLogInput) -> OfflinePackageLog:
        """Persiste registro apenas após confirmação de armazenamento bem-sucedido no cliente."""
        lesson = self._ensure_lesson_eligible_for_user(
            self._repo.get_lesson_with_contents(payload.lesson_id),
            user=user,
        )
        log = self._repo.upsert_download_log(
            user_id=user.id,
            lesson_id=lesson.id,
            content_version=payload.content_version,
            package_size_bytes=payload.package_size_bytes,
        )
        self._db.commit()
        return log

    def remove_offline_package(self, user: User, lesson_id: uuid.UUID) -> bool:
        """Registra remoção local de pacote offline no histórico do usuário."""
        log = self._repo.mark_removed(user_id=user.id, lesson_id=lesson_id)
        if log is None:
            return False
        self._db.commit()
        return True

    def sync_offline_progress(
        self,
        user: User,
        items: list[OfflineSyncItem],
    ) -> OfflineSyncResponse:
        """Reconcilia progresso offline no servidor com regras determinísticas e sem perda."""
        results: list[OfflineSyncItemResult] = []
        conflict_count = 0
        has_premium = self._premium_service.user_has_premium_access(user)

        for item in items:
            lesson = self._repo.get_lesson_with_contents(item.lesson_id)
            if lesson is None:
                conflict_count += 1
                results.append(
                    OfflineSyncItemResult(
                        lesson_id=item.lesson_id,
                        lesson_slug="",
                        outcome="rejected_ineligible",
                        message="Lição não encontrada no servidor.",
                    )
                )
                continue

            try:
                self._ensure_lesson_eligible_for_user(lesson, user=user, has_premium=has_premium)
            except AuthorizationError as exc:
                conflict_count += 1
                results.append(
                    OfflineSyncItemResult(
                        lesson_id=lesson.id,
                        lesson_slug=lesson.slug,
                        outcome="rejected_ineligible",
                        message=str(exc),
                    )
                )
                continue

            steps = self._filter_validated_steps(lesson)
            words = self._filter_validated_words(lesson)
            current_version = compute_lesson_content_version(lesson, steps, words)
            version_drifted = item.content_version != current_version
            total_steps = max(len(steps), 1)
            bounded_step = min(max(item.last_step_order, 1), total_steps)

            existing = self._progress_repo.get_lesson_progress(
                user_id=user.id,
                lesson_id=lesson.id,
            )

            outcome: str
            message: str

            if item.status == "completed":
                was_already_completed = (
                    existing is not None and existing.status == LessonProgressStatus.COMPLETED
                )
                updated = self._progress_service.complete_lesson(
                    user_id=user.id,
                    lesson_id=lesson.id,
                    total_steps=total_steps,
                    lesson_title=lesson.title,
                    commit=False,
                )
                if version_drifted:
                    conflict_count += 1
                    outcome = "conflict_version_drift"
                    message = (
                        "Seu progresso de conclusão foi preservado, mas a lição recebeu "
                        "atualização no servidor. Recomendamos atualizar o pacote offline."
                    )
                elif was_already_completed:
                    conflict_count += 1
                    outcome = "merged_with_server"
                    message = (
                        "Conflito resolvido sem perda: a lição já constava como concluída "
                        "no servidor e o estado concluído foi mantido."
                    )
                else:
                    outcome = "applied"
                    message = "Conclusão offline sincronizada com sucesso."
            else:
                if existing is None:
                    updated = self._progress_service.record_lesson_visit(
                        user_id=user.id,
                        lesson_id=lesson.id,
                        step_order=bounded_step,
                        lesson_title=lesson.title,
                        commit=False,
                    )
                    if version_drifted:
                        conflict_count += 1
                        outcome = "conflict_version_drift"
                        message = (
                            "Progresso inicial aplicado, mas há nova versão desta lição "
                            "no servidor. Atualize o pacote offline quando puder."
                        )
                    else:
                        outcome = "applied"
                        message = "Progresso offline registrado no servidor."
                elif existing.status == LessonProgressStatus.COMPLETED:
                    conflict_count += 1
                    updated = existing
                    outcome = "merged_with_server"
                    message = (
                        "Conflito resolvido sem perda: seu histórico no servidor já tinha "
                        "esta lição concluída; a conclusão foi mantida."
                    )
                else:
                    server_updated = _normalize_utc(existing.updated_at)
                    client_updated = _normalize_utc(item.client_updated_at)
                    merged_step = max(existing.last_step_order, bounded_step)

                    if version_drifted:
                        conflict_count += 1
                        updated = self._progress_service.record_lesson_visit(
                            user_id=user.id,
                            lesson_id=lesson.id,
                            step_order=merged_step,
                            lesson_title=lesson.title,
                            commit=False,
                        )
                        outcome = "conflict_version_drift"
                        message = (
                            f"Versão offline difere da atual ({current_version}). "
                            f"Mantivemos a etapa mais avançada ({merged_step}); atualize o pacote."
                        )
                    elif (
                        client_updated < server_updated
                        and bounded_step <= existing.last_step_order
                    ):
                        updated = existing
                        outcome = "ignored_stale"
                        message = (
                            "Alteração offline mais antiga que o servidor foi ignorada sem "
                            f"regressão (etapa atual: {existing.last_step_order})."
                        )
                    elif existing.last_step_order > bounded_step:
                        conflict_count += 1
                        updated = existing
                        outcome = "merged_with_server"
                        message = (
                            "Conflito entre dispositivos resolvido preservando a etapa mais "
                            f"avançada ({existing.last_step_order})."
                        )
                    else:
                        updated = self._progress_service.record_lesson_visit(
                            user_id=user.id,
                            lesson_id=lesson.id,
                            step_order=merged_step,
                            lesson_title=lesson.title,
                            commit=False,
                        )
                        outcome = "applied"
                        message = f"Progresso atualizado até a etapa {merged_step}."

            self._repo.mark_synced(user_id=user.id, lesson_id=lesson.id)

            results.append(
                OfflineSyncItemResult(
                    lesson_id=lesson.id,
                    lesson_slug=lesson.slug,
                    outcome=outcome,  # type: ignore[arg-type]
                    message=message,
                    server_status=updated.status.value,
                    server_step_order=updated.last_step_order,
                    current_content_version=current_version,
                )
            )

        self._db.commit()
        return OfflineSyncResponse(
            processed_count=len(results),
            conflict_count=conflict_count,
            results=results,
        )
