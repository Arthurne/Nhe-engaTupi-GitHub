"""Dependências FastAPI do módulo cultural."""

from fastapi import Depends
from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.database import get_db
from nheengatupi.modules.culture.service import CultureService


def get_culture_service(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> CultureService:
    """Injeta CultureService por requisição."""
    return CultureService(db=db, settings=settings)
