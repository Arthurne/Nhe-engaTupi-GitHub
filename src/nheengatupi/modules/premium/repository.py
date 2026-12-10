"""Repositório SQLAlchemy para catálogo de planos e acesso Premium."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from nheengatupi.modules.premium.models import (
    SubscriptionPlan,
    SubscriptionStatus,
    UserSubscription,
)
from nheengatupi.shared.mixins import utc_now


class PremiumRepository:
    """Gerencia planos transparentes e assinaturas demonstrativas por usuário."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def list_active_plans(self) -> list[SubscriptionPlan]:
        """Lista planos ativos em ordem (Gratuito primeiro)."""
        stmt = (
            select(SubscriptionPlan)
            .where(SubscriptionPlan.is_active.is_(True))
            .order_by(SubscriptionPlan.is_premium_tier.asc(), SubscriptionPlan.name.asc())
        )
        return list(self._db.scalars(stmt).all())

    def get_plan_by_code(self, code: str) -> SubscriptionPlan | None:
        """Busca plano pelo código único."""
        stmt = select(SubscriptionPlan).where(
            SubscriptionPlan.code == code,
            SubscriptionPlan.is_active.is_(True),
        )
        return self._db.scalar(stmt)

    def create_plan(
        self,
        *,
        code: str,
        name: str,
        description: str,
        price_display: str,
        billing_period_label: str,
        conditions_text: str,
        benefits_text: str,
        is_premium_tier: bool,
        is_demo_pricing: bool,
    ) -> SubscriptionPlan:
        """Persiste definição de plano no banco."""
        plan = SubscriptionPlan(
            code=code,
            name=name,
            description=description,
            price_display=price_display,
            billing_period_label=billing_period_label,
            conditions_text=conditions_text,
            benefits_text=benefits_text,
            is_premium_tier=is_premium_tier,
            is_demo_pricing=is_demo_pricing,
            is_active=True,
        )
        self._db.add(plan)
        self._db.flush()
        return plan

    def get_user_subscription(self, user_id: uuid.UUID) -> UserSubscription | None:
        """Retorna assinatura atual do usuário."""
        stmt = (
            select(UserSubscription)
            .options(joinedload(UserSubscription.plan))
            .where(UserSubscription.user_id == user_id)
        )
        return self._db.scalar(stmt)

    def activate_subscription(
        self,
        *,
        user_id: uuid.UUID,
        plan: SubscriptionPlan,
    ) -> UserSubscription:
        """Ativa ou reativa assinatura controlada mediante confirmação explícita."""
        sub = self.get_user_subscription(user_id)
        now = utc_now()
        if sub is None:
            sub = UserSubscription(
                user_id=user_id,
                plan_id=plan.id,
                status=SubscriptionStatus.ACTIVE,
                confirmed_terms=True,
                activated_at=now,
            )
            self._db.add(sub)
        else:
            sub.plan_id = plan.id
            sub.status = SubscriptionStatus.ACTIVE
            sub.confirmed_terms = True
            sub.activated_at = now
            sub.canceled_at = None
        self._db.flush()
        return sub

    def cancel_subscription(self, sub: UserSubscription) -> UserSubscription:
        """Cancela assinatura sem penalidades."""
        sub.status = SubscriptionStatus.CANCELED
        sub.canceled_at = utc_now()
        self._db.flush()
        return sub
