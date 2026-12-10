"""Repositório SQLAlchemy para metas e histórico transparente de pontos."""

import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from nheengatupi.modules.gamification.models import PointTransaction, StudyGoalProfile


class GamificationRepository:
    """Garante persistência isolada por usuário e idempotência de pontos."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_or_create_profile(self, user_id: uuid.UUID) -> StudyGoalProfile:
        """Retorna perfil de metas do usuário ou cria com valores padrão acessíveis."""
        stmt = select(StudyGoalProfile).where(StudyGoalProfile.user_id == user_id)
        profile = self._db.scalar(stmt)
        if profile is None:
            profile = StudyGoalProfile(
                user_id=user_id,
                total_points=0,
                daily_lesson_goal=1,
                daily_points_goal=20,
            )
            self._db.add(profile)
            self._db.flush()
        return profile

    def has_transaction(
        self,
        *,
        user_id: uuid.UUID,
        source_type: str,
        source_id: uuid.UUID,
    ) -> bool:
        """Verifica se pontos já foram concedidos para evitar duplicidade (UE23)."""
        stmt = select(PointTransaction.id).where(
            PointTransaction.user_id == user_id,
            PointTransaction.source_type == source_type,
            PointTransaction.source_id == source_id,
        )
        return self._db.scalar(stmt) is not None

    def create_transaction(
        self,
        *,
        profile: StudyGoalProfile,
        source_type: str,
        source_id: uuid.UUID,
        points: int,
        reason: str,
    ) -> PointTransaction:
        """Registra pontos positivos e atualiza o saldo acumulado do usuário."""
        tx = PointTransaction(
            user_id=profile.user_id,
            source_type=source_type,
            source_id=source_id,
            points=points,
            reason=reason,
        )
        profile.total_points += points
        self._db.add(tx)
        self._db.flush()
        return tx

    def sum_points_since(self, user_id: uuid.UUID, since: datetime) -> int:
        """Soma pontos acumulados no dia atual para comparação com a meta."""
        stmt = select(func.coalesce(func.sum(PointTransaction.points), 0)).where(
            PointTransaction.user_id == user_id,
            PointTransaction.awarded_at >= since,
        )
        return int(self._db.scalar(stmt) or 0)

    def count_lessons_completed_since(self, user_id: uuid.UUID, since: datetime) -> int:
        """Conta lições concluídas no dia atual para acompanhar meta de lições."""
        stmt = (
            select(func.count())
            .select_from(PointTransaction)
            .where(
                PointTransaction.user_id == user_id,
                PointTransaction.source_type == "lesson_completed",
                PointTransaction.awarded_at >= since,
            )
        )
        return int(self._db.scalar(stmt) or 0)

    def list_transactions(
        self,
        user_id: uuid.UUID,
        *,
        limit: int = 30,
    ) -> list[PointTransaction]:
        """Lista histórico de pontos do usuário em ordem decrescente."""
        stmt = (
            select(PointTransaction)
            .where(PointTransaction.user_id == user_id)
            .order_by(PointTransaction.awarded_at.desc())
            .limit(limit)
        )
        return list(self._db.scalars(stmt).all())
