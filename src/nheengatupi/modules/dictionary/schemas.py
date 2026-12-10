"""Schemas Pydantic de validação para dicionário, frases e revisão editorial."""

from pydantic import BaseModel, Field, field_validator

from nheengatupi.shared.enums import ValidationStatus


class DictionaryEntryDraftInput(BaseModel):
    """Cadastro técnico de verbete sempre iniciado em estado Rascunho."""

    term_tupi: str = Field(min_length=1, max_length=200)
    meaning_pt: str = Field(min_length=1, max_length=400)
    grammatical_class: str | None = Field(default=None, max_length=80)
    example_usage: str | None = Field(default=None, max_length=1500)
    source_reference: str = Field(min_length=3, max_length=500)
    usage_context: str = Field(min_length=3, max_length=1000)
    linguistic_variant: str | None = Field(default=None, max_length=120)
    uncertainty_note: str | None = Field(default=None, max_length=1000)

    @field_validator("term_tupi", "meaning_pt", "source_reference", "usage_context")
    @classmethod
    def strip_required(cls, value: str) -> str:
        """Garante campos obrigatórios preenchidos preservando acentuação original."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Este campo não pode ficar em branco.")
        return cleaned


class EverydayPhraseDraftInput(BaseModel):
    """Cadastro técnico de frase cotidiana sempre iniciado em estado Rascunho."""

    category: str = Field(min_length=2, max_length=100)
    phrase_tupi: str = Field(min_length=2, max_length=1000)
    translation_pt: str = Field(min_length=2, max_length=1000)
    source_reference: str = Field(min_length=3, max_length=500)
    usage_context: str = Field(min_length=3, max_length=1000)
    linguistic_variant: str | None = Field(default=None, max_length=120)
    uncertainty_note: str | None = Field(default=None, max_length=1000)

    @field_validator(
        "category",
        "phrase_tupi",
        "translation_pt",
        "source_reference",
        "usage_context",
    )
    @classmethod
    def strip_required(cls, value: str) -> str:
        """Remove espaços extras preservando acentuação e grafia original."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Este campo não pode ficar em branco.")
        return cleaned


class EditorialStatusTransitionInput(BaseModel):
    """Transição editorial de status de verbete ou frase."""

    target_status: ValidationStatus
    note: str | None = Field(default=None, max_length=1000)

    @field_validator("note")
    @classmethod
    def clean_note(cls, value: str | None) -> str | None:
        """Normaliza nota opcional."""
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None
