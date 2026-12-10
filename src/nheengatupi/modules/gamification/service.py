"""Serviço de regras de negócio de pontuação transparente e metas não punitivas (US08)."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from nheengatupi.core.exceptions import ValidationDomainError
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.gamification.models import PointTransaction, StudyGoalProfile
from nheengatupi.modules.gamification.repository import GamificationRepository
from nheengatupi.modules.gamification.schemas import StudyGoalUpdateInput

POINTS_RULES: tuple[tuple[str, int, str], ...] = (
    ("lesson_completed", 10, "Concluir uma lição básica (uma vez por lição)"),
    ("quiz_completed", 5, "Concluir um quiz prático (independentemente de erros)"),
    ("quiz_perfect_bonus", 5, "Bônus adicional ao acertar todas as questões de uma tentativa"),
    ("content_reviewed", 3, "Revisar uma lição ou palavra estudada (primeira revisão)"),
)


@dataclass(frozen=True)
class GoalsDashboardResult:
    """Visão individual de pontos, metas diárias, feedback respeitoso e regras."""

    profile: StudyGoalProfile
    points_today: int
    lessons_today: int
    goal_percent: int
    lessons_goal_percent: int
    goal_reached_today: bool
    feedback_message: str
    transactions: list[PointTransaction]
    rules: tuple[tuple[str, int, str], ...]


class GamificationService:
    """Aplica pontuação justa, valida metas sem culpa e expõe extrato transparente."""

    def __init__(self, db: Session) -> None:
        self._db = db
        self._repo = GamificationRepository(db)

    def award_points(
        self,
        *,
        user_id: uuid.UUID,
        source_type: str,
        source_id: uuid.UUID,
        points: int,
        reason: str,
        commit: bool = False,
    ) -> PointTransaction | None:
        """Concede pontos de forma idempotente mantendo regras objetivas (UE23)."""
        if points <= 0:
            raise ValidationDomainError("A pontuação concedida deve ser positiva.")
        if self._repo.has_transaction(
            user_id=user_id,
            source_type=source_type,
            source_id=source_id,
        ):
            return None
        profile = self._repo.get_or_create_profile(user_id)
        tx = self._repo.create_transaction(
            profile=profile,
            source_type=source_type,
            source_id=source_id,
            points=points,
            reason=reason,
        )
        if commit:
            self._db.commit()
        return tx

    def get_dashboard(self, user: User) -> GoalsDashboardResult:
        """Retorna pontos totais, progresso da meta diária e feedback gentil."""
        profile = self._repo.get_or_create_profile(user.id)
        self._db.commit()

        today_start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        points_today = self._repo.sum_points_since(user.id, today_start)
        lessons_today = self._repo.count_lessons_completed_since(user.id, today_start)
        goal_percent = min(100, round(points_today * 100 / profile.daily_points_goal))
        lessons_goal_percent = min(100, round(lessons_today * 100 / profile.daily_lesson_goal))
        goal_reached = (
            points_today >= profile.daily_points_goal
            or lessons_today >= profile.daily_lesson_goal
        )

        if goal_reached:
            feedback = (
                "Você atingiu sua meta diária de estudo. "
                "Lembre-se de que aprender em etapas curtas e constantes vale mais que pressa."
            )
        elif points_today > 0:
            remaining = profile.daily_points_goal - points_today
            feedback = (
                f"Você já somou {points_today} ponto(s) hoje — faltam {remaining} para sua meta "
                "configurada. Siga no seu ritmo."
            )
        else:
            feedback = (
                "Você pode estudar no seu tempo. Fazer pausas faz parte da rotina e não gera "
                "qualquer penalidade em seus pontos."
            )

        transactions = self._repo.list_transactions(user.id)
        return GoalsDashboardResult(
            profile=profile,
            points_today=points_today,
            lessons_today=lessons_today,
            goal_percent=goal_percent,
            lessons_goal_percent=lessons_goal_percent,
            goal_reached_today=goal_reached,
            feedback_message=feedback,
            transactions=transactions,
            rules=POINTS_RULES,
        )

    def update_goals(self, user: User, payload: StudyGoalUpdateInput) -> StudyGoalProfile:
        """Atualiza metas diárias dentro de limites realistas e sem punições."""
        profile = self._repo.get_or_create_profile(user.id)
        profile.daily_lesson_goal = payload.daily_lesson_goal
        profile.daily_points_goal = payload.daily_points_goal
        self._db.commit()
        return profile
