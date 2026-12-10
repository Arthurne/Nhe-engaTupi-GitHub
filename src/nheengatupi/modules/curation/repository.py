"""Repositório SQLAlchemy para sinalizações de conteúdo e logs de auditoria editorial."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from nheengatupi.modules.curation.models import (
    ContentReport,
    CurationAuditLog,
    ReportStatus,
    ReportTargetType,
)
from nheengatupi.shared.enums import ValidationStatus
from nheengatupi.shared.mixins import utc_now


class CurationRepository:
    """Encapsula persistência de reportes e trilhas de auditoria editorial."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def create_report(
        self,
        *,
        target_type: ReportTargetType,
        target_reference: str,
        description: str,
        reporter_user_id: uuid.UUID | None,
    ) -> ContentReport:
        """Registra nova sinalização de conteúdo."""
        report = ContentReport(
            target_type=target_type,
            target_reference=target_reference,
            description=description,
            reporter_user_id=reporter_user_id,
            status=ReportStatus.OPEN,
        )
        self._db.add(report)
        self._db.flush()
        return report

    def list_reports(self, status_filter: ReportStatus | None = None) -> list[ContentReport]:
        """Lista sinalizações ordenadas das mais recentes para as mais antigas."""
        stmt = select(ContentReport).order_by(ContentReport.created_at.desc())
        if status_filter is not None:
            stmt = stmt.where(ContentReport.status == status_filter)
        return list(self._db.scalars(stmt).all())

    def get_report_by_id(self, report_id: uuid.UUID) -> ContentReport | None:
        """Busca sinalização específica por ID."""
        stmt = select(ContentReport).where(ContentReport.id == report_id)
        return self._db.scalar(stmt)

    def update_report_status(
        self,
        report: ContentReport,
        *,
        status: ReportStatus,
        resolution_note: str | None,
        reviewer_user_id: uuid.UUID,
    ) -> ContentReport:
        """Atualiza estado da sinalização e registra revisor responsável."""
        report.status = status
        report.resolution_note = resolution_note
        report.reviewed_by_user_id = reviewer_user_id
        report.reviewed_at = utc_now()
        self._db.flush()
        return report

    def record_audit_transition(
        self,
        *,
        target_type: ReportTargetType,
        target_reference: str,
        from_status: ValidationStatus,
        to_status: ValidationStatus,
        actor_user_id: uuid.UUID | None,
        note: str | None = None,
    ) -> CurationAuditLog:
        """Persiste registro histórico de mudança editorial de conteúdo."""
        entry = CurationAuditLog(
            target_type=target_type,
            target_reference=target_reference,
            from_status=from_status,
            to_status=to_status,
            actor_user_id=actor_user_id,
            note=note,
        )
        self._db.add(entry)
        self._db.flush()
        return entry
