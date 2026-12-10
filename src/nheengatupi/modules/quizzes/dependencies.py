"""Dependências FastAPI do módulo de quizzes."""

from fastapi import Depends
from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.database import get_db
from nheengatupi.modules.quizzes.service import QuizService


def get_quiz_service(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> QuizService:
    """Injeta QuizService por requisição."""
    return QuizService(db=db, settings=settings)
