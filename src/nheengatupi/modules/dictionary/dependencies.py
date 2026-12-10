"""Dependências FastAPI do módulo de dicionário e frases cotidianas."""

from fastapi import Depends
from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.database import get_db
from nheengatupi.modules.dictionary.service import DictionaryService


def get_dictionary_service(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> DictionaryService:
    """Injeta DictionaryService por requisição."""
    return DictionaryService(db=db, settings=settings)
