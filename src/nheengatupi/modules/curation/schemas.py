"""Schemas Pydantic de validação para sinalização de erros e triagem editorial."""

from pydantic import BaseModel, Field, field_validator

from nheengatupi.modules.curation.models import ReportStatus, ReportTargetType


class ContentReportCreate(BaseModel):
    """Dados para registro de sinalização de conteúdo (UE13)."""

    target_type: ReportTargetType = ReportTargetType.OTHER
    target_reference: str = Field(min_length=2, max_length=200)
    description: str = Field(min_length=10, max_length=2000)

    @field_validator("target_reference", "description")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        """Remove espaços extras e garante conteúdo significativo."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Este campo não pode ficar em branco.")
        return cleaned


class ReportStatusUpdate(BaseModel):
    """Atualização de status e nota de resolução por curador/administrador."""

    status: ReportStatus
    resolution_note: str | None = Field(default=None, max_length=1500)

    @field_validator("resolution_note")
    @classmethod
    def clean_note(cls, value: str | None) -> str | None:
        """Normaliza nota opcional."""
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None
