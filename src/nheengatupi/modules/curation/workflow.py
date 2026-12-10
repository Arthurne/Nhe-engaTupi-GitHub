"""Política editorial, máquina de 5 estados e regras de visibilidade ética."""

from collections.abc import Mapping

from sqlalchemy import Select, or_

from nheengatupi.core.exceptions import ValidationDomainError
from nheengatupi.shared.enums import ValidationStatus
from nheengatupi.shared.mixins import ProvenanceMixin

ALLOWED_STATUS_TRANSITIONS: Mapping[ValidationStatus, frozenset[ValidationStatus]] = {
    ValidationStatus.RASCUNHO: frozenset(
        {ValidationStatus.PENDENTE_VALIDACAO, ValidationStatus.ARQUIVADO}
    ),
    ValidationStatus.PENDENTE_VALIDACAO: frozenset(
        {
            ValidationStatus.VALIDADO,
            ValidationStatus.REJEITADO,
            ValidationStatus.RASCUNHO,
            ValidationStatus.ARQUIVADO,
        }
    ),
    ValidationStatus.VALIDADO: frozenset(
        {ValidationStatus.ARQUIVADO, ValidationStatus.PENDENTE_VALIDACAO}
    ),
    ValidationStatus.REJEITADO: frozenset(
        {
            ValidationStatus.RASCUNHO,
            ValidationStatus.PENDENTE_VALIDACAO,
            ValidationStatus.ARQUIVADO,
        }
    ),
    ValidationStatus.ARQUIVADO: frozenset({ValidationStatus.RASCUNHO}),
}

STATUS_LABELS_PT: Mapping[ValidationStatus, str] = {
    ValidationStatus.RASCUNHO: "Rascunho",
    ValidationStatus.PENDENTE_VALIDACAO: "Pendente de validação",
    ValidationStatus.VALIDADO: "Validado",
    ValidationStatus.REJEITADO: "Rejeitado",
    ValidationStatus.ARQUIVADO: "Arquivado",
}


def validate_content_transition(
    *,
    current_status: ValidationStatus,
    target_status: ValidationStatus,
    source_reference: str | None,
    usage_context: str | None,
    validated_by: str | None,
    is_demo_data: bool = False,
) -> None:
    """Valida transição entre os 5 estados editoriais e invariantes éticos de publicação."""
    if current_status == target_status:
        return

    allowed_targets = ALLOWED_STATUS_TRANSITIONS.get(current_status, frozenset())
    if target_status not in allowed_targets:
        raise ValidationDomainError(
            f"Transição editorial não permitida: "
            f"'{STATUS_LABELS_PT[current_status]}' para '{STATUS_LABELS_PT[target_status]}'."
        )

    if target_status == ValidationStatus.VALIDADO:
        if is_demo_data:
            raise ValidationDomainError(
                "Conteúdos marcados como demonstrativos não podem receber status 'Validado'."
            )
        if not source_reference or len(source_reference.strip()) < 3:
            raise ValidationDomainError(
                "Não é possível validar conteúdo sem identificação clara da fonte."
            )
        if not usage_context or len(usage_context.strip()) < 3:
            raise ValidationDomainError(
                "Não é possível validar conteúdo sem contexto de uso informado."
            )
        if not validated_by or len(validated_by.strip()) < 2:
            raise ValidationDomainError(
                "É necessário identificar o responsável pela validação para publicar como Validado."
            )


def apply_public_content_filter[T: ProvenanceMixin](
    stmt: Select,
    model_cls: type[T],
    *,
    include_demo: bool = False,
) -> Select:
    """Restringe consultas públicas a conteúdo validado (ou demonstrativo sinalizado)."""
    if include_demo:
        return stmt.where(
            or_(
                model_cls.validation_status == ValidationStatus.VALIDADO,
                model_cls.is_demo_data.is_(True),
            )
        )
    return stmt.where(
        model_cls.validation_status == ValidationStatus.VALIDADO,
        model_cls.is_demo_data.is_(False),
    )


def build_demo_provenance(context_note: str) -> dict[str, object]:
    """Gera metadados explícitos para dados demonstrativos usados em desenvolvimento/testes."""
    return {
        "source_reference": (
            "DADO DEMONSTRATIVO DE DESENVOLVIMENTO — não representa fonte Tupi autêntica."
        ),
        "usage_context": context_note,
        "linguistic_variant": "Demonstrativo (não autêntico)",
        "uncertainty_note": (
            "Registro ilustrativo criado apenas para testar interface e fluxos técnicos."
        ),
        "validation_status": ValidationStatus.RASCUNHO,
        "validated_by": None,
        "validated_at": None,
        "is_demo_data": True,
    }
