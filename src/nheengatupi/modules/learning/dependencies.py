"""Dependências FastAPI do módulo de aprendizagem."""

from fastapi import Depends
from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.database import get_db
from nheengatupi.modules.learning.service import LearningService


def get_learning_service(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> LearningService:
    """Injeta LearningService por requisição."""
    return LearningService(db=db, settings=settings)
