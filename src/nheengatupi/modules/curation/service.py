"""Serviço de curadoria editorial, validação de transições e triagem de sinalizações (UE13)."""

import logging
import uuid

from sqlalchemy.orm import Session

from nheengatupi.core.exceptions import NotFoundError, ValidationDomainError
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.curation.models import (
    ContentReport,
    ReportStatus,
    ReportTargetType,
)
from nheengatupi.modules.curation.repository import CurationRepository
from nheengatupi.modules.curation.schemas import ContentReportCreate, ReportStatusUpdate
from nheengatupi.modules.curation.workflow import validate_content_transition
from nheengatupi.shared.enums import ValidationStatus
from nheengatupi.shared.mixins import ProvenanceMixin, utc_now

logger = logging.getLogger("nheengatupi.curation")


class CurationService:
    """Coordena sinalizações de usuários e governança dos 5 estados editoriais."""

    def __init__(self, db: Session) -> None:
        self._db = db
        self._repo = CurationRepository(db)

    def submit_report(
        self,
        payload: ContentReportCreate,
        reporter: User | None = None,
    ) -> ContentReport:
        """Registra sinalização de erro ou contextualização sem exigir login obrigatório."""
        report = self._repo.create_report(
            target_type=payload.target_type,
            target_reference=payload.target_reference,
            description=payload.description,
            reporter_user_id=reporter.id if reporter else None,
        )
        self._db.commit()
        logger.info(
            "Sinalização de conteúdo registrada report_id=%s target_type=%s",
            report.id,
            report.target_type.value,
        )
        return report

    def list_reports(self, status_filter: ReportStatus | None = None) -> list[ContentReport]:
        """Retorna fila de sinalizações para revisão pela equipe."""
        return self._repo.list_reports(status_filter=status_filter)

    def update_report_status(
        self,
        report_id: uuid.UUID,
        payload: ReportStatusUpdate,
        reviewer: User,
    ) -> ContentReport:
        """Atualiza status e nota de avaliação de uma sinalização registrada."""
        report = self._repo.get_report_by_id(report_id)
        if report is None:
            raise NotFoundError("Sinalização não encontrada.")

        if (
            payload.status in {ReportStatus.RESOLVED, ReportStatus.DISMISSED}
            and not payload.resolution_note
        ):
            raise ValidationDomainError(
                "Informe uma justificativa ou nota de resolução ao encerrar a sinalização."
            )

        updated = self._repo.update_report_status(
            report,
            status=payload.status,
            resolution_note=payload.resolution_note,
            reviewer_user_id=reviewer.id,
        )
        self._db.commit()
        logger.info(
            "Sinalização atualizada report_id=%s status=%s",
            updated.id,
            updated.status.value,
        )
        return updated

    def transition_content_status(
        self,
        *,
        item: ProvenanceMixin,
        target_type: ReportTargetType,
        target_reference: str,
        target_status: ValidationStatus,
        reviewer: User,
        note: str | None = None,
    ) -> None:
        """Executa transição editorial validada entre os 5 estados com registro em auditoria."""
        current_status = item.validation_status
        validator_label = reviewer.display_name or f"Curadoria ({reviewer.role.value})"

        validate_content_transition(
            current_status=current_status,
            target_status=target_status,
            source_reference=item.source_reference,
            usage_context=item.usage_context,
            validated_by=validator_label,
            is_demo_data=item.is_demo_data,
        )

        item.validation_status = target_status
        if target_status == ValidationStatus.VALIDADO:
            item.validated_by = validator_label
            item.validated_at = utc_now()

        self._repo.record_audit_transition(
            target_type=target_type,
            target_reference=target_reference,
            from_status=current_status,
            to_status=target_status,
            actor_user_id=reviewer.id,
            note=note,
        )
        self._db.flush()
