"""Dependências FastAPI e rotas de streaming seguro do módulo de áudio (US04)."""

import uuid

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.database import get_db
from nheengatupi.modules.audio.service import AudioService
from nheengatupi.modules.auth.dependencies import get_current_user_optional
from nheengatupi.modules.auth.models import User

router = APIRouter(prefix="/audio", tags=["audio"])


def get_audio_service(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AudioService:
    """Injeta AudioService por requisição."""
    return AudioService(db=db, settings=settings)


@router.get("/{audio_id}/stream")
def stream_audio(
    audio_id: uuid.UUID,
    current_user: User | None = Depends(get_current_user_optional),
    audio_service: AudioService = Depends(get_audio_service),
):
    """Serve arquivo de áudio somente quando validado, autorizado e existente."""
    audio, file_path = audio_service.get_streamable_audio(audio_id, user=current_user)
    return FileResponse(path=file_path, media_type=audio.mime_type)
