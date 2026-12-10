"""Serviço de regras de negócio para transparência Premium e controle de acesso (US10)."""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from nheengatupi.core.exceptions import NotFoundError, ValidationDomainError
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.premium.models import (
    SubscriptionPlan,
    SubscriptionStatus,
    UserSubscription,
)
from nheengatupi.modules.premium.repository import PremiumRepository
from nheengatupi.modules.premium.schemas import PremiumSubscribeInput


@dataclass(frozen=True)
class PremiumOverviewResult:
    """Dados comparativos transparentes entre plano gratuito e Premium demonstrativo."""

    plans: list[SubscriptionPlan]
    user_subscription: UserSubscription | None
    has_active_premium: bool


class PremiumService:
    """Garante transparência comercial, base gratuita útil e controle de acesso."""

    def __init__(self, db: Session) -> None:
        self._db = db
        self._repo = PremiumRepository(db)

    def ensure_default_plans_exist(self) -> list[SubscriptionPlan]:
        """Garante catálogo inicial sem inventar preços comerciais reais."""
        plans = self._repo.list_active_plans()
        if plans:
            return plans

        self._repo.create_plan(
            code="free",
            name="Plano Gratuito",
            description="Acesso completo aos recursos essenciais de estudo introdutório.",
            price_display="Gratuito (R$ 0,00)",
            billing_period_label="Sem cobrança e sem prazo de expiração",
            conditions_text=(
                "Disponível sem assinatura. Recursos básicos como lições introdutórias, "
                "dicionário e conteúdos culturais permanecem acessíveis gratuitamente (UE16)."
            ),
            benefits_text=(
                "Lições básicas gratuitas (US01)\n"
                "Quizzes com feedback educativo (US02)\n"
                "História e cultura indígena com fontes (US03)\n"
                "Dicionário Tupi–Português e frases cotidianas (US09, US11)\n"
                "Progresso privado, revisão e metas ajustáveis (US05, US06, US08)"
            ),
            is_premium_tier=False,
            is_demo_pricing=False,
        )
        self._repo.create_plan(
            code="premium_demo",
            name="Acesso Premium (Demonstrativo)",
            description=(
                "Desbloqueia lições e trilhas de aprofundamento marcadas como Premium "
                "para testes funcionais."
            ),
            price_display=(
                "Valor comercial a definir pela equipe (R$ 0,00 — modo demonstrativo sem cobrança)"
            ),
            billing_period_label="Condições comerciais e gateway de pagamento em definição",
            conditions_text=(
                "Nenhum pagamento real é processado nesta versão. Não há cobrança automática, "
                "nem integração com gateway financeiro. O cancelamento é imediato a qualquer "
                "momento."
            ),
            benefits_text=(
                "Tudo o que está incluído no Plano Gratuito\n"
                "Acesso às lições avançadas e trilhas marcadas como Premium\n"
                "Download offline de pacotes Premium compatíveis"
            ),
            is_premium_tier=True,
            is_demo_pricing=True,
        )
        self._db.commit()
        return self._repo.list_active_plans()

    def get_overview(self, user: User | None) -> PremiumOverviewResult:
        """Retorna tabela comparativa e estado atual do usuário."""
        plans = self.ensure_default_plans_exist()
        sub = self._repo.get_user_subscription(user.id) if user is not None else None
        has_active = self.user_has_premium_access(user)
        return PremiumOverviewResult(
            plans=plans,
            user_subscription=sub,
            has_active_premium=has_active,
        )

    def user_has_premium_access(self, user: User | None) -> bool:
        """Verifica se o usuário possui acesso Premium ativo."""
        if user is None:
            return False
        sub = self._repo.get_user_subscription(user.id)
        if sub is None or sub.status != SubscriptionStatus.ACTIVE:
            return False
        return bool(sub.plan and sub.plan.is_premium_tier)

    def activate_demo_premium(self, user: User, payload: PremiumSubscribeInput) -> UserSubscription:
        """Ativa acesso demonstrativo somente após confirmação explícita das condições."""
        if not payload.confirm_conditions:
            raise ValidationDomainError(
                "É necessário confirmar explicitamente que leu os limites e condições antes de "
                "ativar o acesso."
            )
        self.ensure_default_plans_exist()
        plan = self._repo.get_plan_by_code(payload.plan_code)
        if plan is None or not plan.is_premium_tier:
            raise NotFoundError("Plano Premium solicitado não encontrado.")

        sub = self._repo.activate_subscription(user_id=user.id, plan=plan)
        self._db.commit()
        return sub

    def cancel_subscription(self, user: User) -> None:
        """Cancela acesso Premium de forma transparente e sem atrito."""
        sub = self._repo.get_user_subscription(user.id)
        if sub is None or sub.status != SubscriptionStatus.ACTIVE:
            raise NotFoundError("Nenhuma assinatura Premium ativa encontrada.")
        self._repo.cancel_subscription(sub)
        self._db.commit()
