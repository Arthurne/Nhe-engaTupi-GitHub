"""Schemas Pydantic para atualização segura de metas de estudo (US08)."""

from pydantic import BaseModel, Field


class StudyGoalUpdateInput(BaseModel):
    """Faixas realistas de meta diária sem pressão excessiva (UE08, UE18)."""

    daily_lesson_goal: int = Field(ge=1, le=10)
    daily_points_goal: int = Field(ge=10, le=200)
