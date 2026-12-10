"""Testes unitários da máquina de 5 estados, proveniência e filtro ético de conteúdo."""

import pytest
from sqlalchemy import Integer, String, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from nheengatupi.core.exceptions import ValidationDomainError
from nheengatupi.modules.curation.workflow import (
    apply_public_content_filter,
    build_demo_provenance,
    validate_content_transition,
)
from nheengatupi.shared.enums import ValidationStatus
from nheengatupi.shared.mixins import ProvenanceMixin


class _LocalTestBase(DeclarativeBase):
    pass


class _SampleContentModel(_LocalTestBase, ProvenanceMixin):
    __tablename__ = "_test_sample_content"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(100), nullable=False)


def test_valid_editorial_lifecycle_transitions() -> None:
    """Permite fluxo editorial completo: Rascunho -> Pendente -> Validado -> Arquivado."""
    validate_content_transition(
        current_status=ValidationStatus.RASCUNHO,
        target_status=ValidationStatus.PENDENTE_VALIDACAO,
        source_reference="Navarro (2013)",
        usage_context="Uso introdutório",
        validated_by=None,
    )
    validate_content_transition(
        current_status=ValidationStatus.PENDENTE_VALIDACAO,
        target_status=ValidationStatus.VALIDADO,
        source_reference="Navarro (2013)",
        usage_context="Uso introdutório",
        validated_by="Revisora Humana",
    )
    validate_content_transition(
        current_status=ValidationStatus.VALIDADO,
        target_status=ValidationStatus.ARQUIVADO,
        source_reference="Navarro (2013)",
        usage_context="Uso introdutório",
        validated_by="Revisora Humana",
    )


def test_blocks_direct_draft_to_validated_or_demo_promotion() -> None:
    """Impede pular revisão humana e proíbe promover dado demonstrativo para Validado."""
    with pytest.raises(ValidationDomainError, match="Transição editorial não permitida"):
        validate_content_transition(
            current_status=ValidationStatus.RASCUNHO,
            target_status=ValidationStatus.VALIDADO,
            source_reference="Fonte X",
            usage_context="Contexto X",
            validated_by="Curadoria",
        )

    with pytest.raises(ValidationDomainError, match="demonstrativos"):
        validate_content_transition(
            current_status=ValidationStatus.PENDENTE_VALIDACAO,
            target_status=ValidationStatus.VALIDADO,
            source_reference="Fonte X",
            usage_context="Contexto X",
            validated_by="Curadoria",
            is_demo_data=True,
        )


def test_blocks_validation_without_source_context_or_validator() -> None:
    """Exige fonte, contexto de uso e validador antes de publicar como Validado."""
    with pytest.raises(ValidationDomainError, match="fonte"):
        validate_content_transition(
            current_status=ValidationStatus.PENDENTE_VALIDACAO,
            target_status=ValidationStatus.VALIDADO,
            source_reference="",
            usage_context="Contexto válido",
            validated_by="Curadoria",
        )

    with pytest.raises(ValidationDomainError, match="contexto"):
        validate_content_transition(
            current_status=ValidationStatus.PENDENTE_VALIDACAO,
            target_status=ValidationStatus.VALIDADO,
            source_reference="Fonte bibliográfica",
            usage_context=" ",
            validated_by="Curadoria",
        )

    with pytest.raises(ValidationDomainError, match="responsável pela validação"):
        validate_content_transition(
            current_status=ValidationStatus.PENDENTE_VALIDACAO,
            target_status=ValidationStatus.VALIDADO,
            source_reference="Fonte bibliográfica",
            usage_context="Contexto válido",
            validated_by=None,
        )


def test_build_demo_provenance_is_explicitly_marked() -> None:
    """Garante que dados demonstrativos carregam sinalização clara e não nascem validados."""
    meta = build_demo_provenance("Teste de layout de lição")
    assert meta["is_demo_data"] is True
    assert meta["validation_status"] == ValidationStatus.RASCUNHO
    assert meta["validated_by"] is None
    assert "DEMONSTRATIVO" in str(meta["source_reference"])


def test_public_content_filter_excludes_unvalidated_content() -> None:
    """Verifica cláusula SQL de bloqueio de rascunhos/pendentes/rejeitados/arquivados."""
    strict_sql = str(
        apply_public_content_filter(select(_SampleContentModel), _SampleContentModel)
    )
    assert "validation_status" in strict_sql
    assert "is_demo_data" in strict_sql
