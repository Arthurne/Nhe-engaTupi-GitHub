"""Dependências FastAPI do módulo de progresso e revisão."""

from fastapi import Depends
from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.database import get_db
from nheengatupi.modules.progress.service import ProgressService


def get_progress_service(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ProgressService:
    """Injeta ProgressService por requisição."""
    return ProgressService(db=db, settings=settings)
