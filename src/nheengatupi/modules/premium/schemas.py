"""Schemas Pydantic para confirmação explícita de condições Premium (UE05)."""

from pydantic import BaseModel, Field


class PremiumSubscribeInput(BaseModel):
    """Exige confirmação informada antes de ativar acesso demonstrativo."""

    plan_code: str = Field(min_length=2, max_length=60)
    confirm_conditions: bool = Field(default=False)
