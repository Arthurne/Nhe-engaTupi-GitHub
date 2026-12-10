"""Dependências FastAPI do módulo de curadoria editorial."""

from fastapi import Depends
from sqlalchemy.orm import Session

from nheengatupi.core.database import get_db
from nheengatupi.modules.curation.service import CurationService


def get_curation_service(db: Session = Depends(get_db)) -> CurationService:
    """Injeta CurationService por requisição."""
    return CurationService(db=db)
