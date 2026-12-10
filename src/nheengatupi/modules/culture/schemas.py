"""Schemas de validação para cadastro em rascunho de conteúdo cultural (US03)."""

import re

from pydantic import BaseModel, Field, field_validator


class CulturalArticleDraftInput(BaseModel):
    """Entrada técnica para criação de artigo cultural sempre iniciado em Rascunho."""

    slug: str = Field(min_length=3, max_length=120)
    title: str = Field(min_length=3, max_length=200)
    summary: str = Field(min_length=10, max_length=1000)
    body_text: str = Field(min_length=20, max_length=10000)
    cultural_region_or_people: str | None = Field(default=None, max_length=200)
    source_reference: str = Field(min_length=3, max_length=500)
    usage_context: str = Field(min_length=3, max_length=1000)
    uncertainty_note: str | None = Field(default=None, max_length=1000)
    references_list: str | None = Field(default=None, max_length=2000)

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value: str) -> str:
        """Normaliza e valida identificador amigável de URL."""
        cleaned = value.strip().lower()
        if not re.fullmatch(r"[a-z0-9-]+", cleaned):
            raise ValueError("O slug deve conter apenas letras minúsculas, números e hífen.")
        return cleaned
