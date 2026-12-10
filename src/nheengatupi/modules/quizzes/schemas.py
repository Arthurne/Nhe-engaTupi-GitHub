"""Schemas de entrada e validação do módulo de quizzes."""

import uuid

from pydantic import BaseModel, Field, field_validator


class QuizAnswerInput(BaseModel):
    """Submissão de alternativa selecionada para uma questão do quiz."""

    question_id: uuid.UUID
    option_id: uuid.UUID
    quiz_state: str = ""
    attempt_id: uuid.UUID | None = None


class QuizQuestionDraftInput(BaseModel):
    """Cadastro técnico de questão no banco de questões sempre em Rascunho."""

    prompt: str = Field(min_length=5, max_length=1000)
    explanation_text: str = Field(min_length=5, max_length=2000)
    correct_option: str = Field(min_length=1, max_length=300)
    distractor_1: str = Field(min_length=1, max_length=300)
    distractor_2: str | None = Field(default=None, max_length=300)
    source_reference: str = Field(min_length=3, max_length=500)
    usage_context: str = Field(min_length=3, max_length=1000)

    @field_validator("prompt", "explanation_text", "correct_option", "distractor_1")
    @classmethod
    def strip_required(cls, value: str) -> str:
        """Garante texto não vazio."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Este campo é obrigatório.")
        return cleaned
