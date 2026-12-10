"""Schemas de visualização e cadastro em rascunho do módulo de aprendizagem (US01)."""

import re
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

from nheengatupi.shared.enums import ValidationStatus


class LessonDraftInput(BaseModel):
    """Entrada técnica para criação de lição sempre em estado Rascunho."""

    slug: str = Field(min_length=3, max_length=120)
    title: str = Field(min_length=3, max_length=200)
    summary: str = Field(min_length=10, max_length=1000)
    category: str = Field(default="Introdução", min_length=2, max_length=80)
    level_order: int = Field(default=1, ge=1, le=500)
    source_reference: str = Field(min_length=3, max_length=500)
    usage_context: str = Field(min_length=3, max_length=1000)
    linguistic_variant: str | None = Field(default=None, max_length=120)

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value: str) -> str:
        """Normaliza e valida slug amigável."""
        cleaned = value.strip().lower()
        if not re.fullmatch(r"[a-z0-9-]+", cleaned):
            raise ValueError("O slug deve conter apenas letras minúsculas, números e hífen.")
        return cleaned


class LessonSummaryView(BaseModel):
    """Resumo seguro de uma lição para listagem."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    title: str
    summary: str
    category: str
    level_order: int
    is_premium: bool
    offline_compatible: bool
    source_reference: str
    linguistic_variant: str | None
    validation_status: ValidationStatus
    is_demo_data: bool


class LessonStepView(BaseModel):
    """Etapa exibida na leitura progressiva da lição."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    step_order: int
    title: str
    content_body: str
    tupi_term: str | None
    portuguese_meaning: str | None
    source_reference: str
    usage_context: str
    linguistic_variant: str | None
    uncertainty_note: str | None
    is_demo_data: bool
