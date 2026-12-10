"""Serviço de consulta das 10 Lições de Tupi Antigo e avaliação dos 20 Quizzes."""

from dataclasses import dataclass

from nheengatupi.core.exceptions import NotFoundError, ValidationDomainError
from nheengatupi.modules.tupi_pedagogy.data import (
    PEDAGOGY_SOURCE_NOTE,
    TUPI_LESSONS,
    TUPI_QUIZZES,
    TupiLesson,
    TupiQuizQuestion,
)

_LESSONS_BY_NUMBER: dict[int, TupiLesson] = {lesson.number: lesson for lesson in TUPI_LESSONS}
_QUIZZES_BY_NUMBER: dict[int, TupiQuizQuestion] = {quiz.number: quiz for quiz in TUPI_QUIZZES}


@dataclass(frozen=True)
class TupiQuizFeedback:
    """Resultado da verificação de uma questão sem exposição prévia de gabarito."""

    quiz_number: int
    selected_key: str
    selected_text: str
    is_correct: bool
    correct_key: str
    correct_text: str
    headline: str
    message: str
    explanation: str


def list_tupi_lessons() -> tuple[tuple[TupiLesson, ...], dict[str, str]]:
    """Retorna todas as 10 lições em ordem e a identificação discreta da fonte."""
    return TUPI_LESSONS, PEDAGOGY_SOURCE_NOTE


def get_tupi_lesson(lesson_number: int) -> tuple[TupiLesson, int | None, int | None]:
    """Retorna uma lição específica (1 a 10) com números anterior e seguinte."""
    lesson = _LESSONS_BY_NUMBER.get(lesson_number)
    if lesson is None:
        raise NotFoundError("Lição não encontrada.")
    prev_num = lesson_number - 1 if lesson_number > 1 else None
    next_num = lesson_number + 1 if lesson_number < len(TUPI_LESSONS) else None
    return lesson, prev_num, next_num


def list_tupi_quizzes() -> tuple[tuple[TupiQuizQuestion, ...], dict[str, str]]:
    """Retorna todas as 20 questões em ordem e a identificação discreta da fonte."""
    return TUPI_QUIZZES, PEDAGOGY_SOURCE_NOTE


def evaluate_tupi_quiz_answer(quiz_number: int, selected_key: str) -> TupiQuizFeedback:
    """Avalia a alternativa escolhida e libera a explicação fiel à fonte após a escolha."""
    quiz = _QUIZZES_BY_NUMBER.get(quiz_number)
    if quiz is None:
        raise NotFoundError("Questão de quiz não encontrada.")

    cleaned_key = selected_key.strip().lower()
    options_by_key = {opt.key: opt for opt in quiz.options}
    chosen = options_by_key.get(cleaned_key)
    if chosen is None:
        raise ValidationDomainError("Selecione uma alternativa válida antes de verificar.")

    correct_opt = options_by_key[quiz.correct_key]
    is_correct = chosen.key == quiz.correct_key
    if is_correct:
        headline = "Resposta correta!"
        message = f"Você marcou {chosen.key}) {chosen.text}."
    else:
        headline = "Vale revisar com calma"
        message = (
            f"Você marcou {chosen.key}) {chosen.text}. "
            f"A resposta registrada na fonte é {correct_opt.key}) {correct_opt.text}."
        )

    return TupiQuizFeedback(
        quiz_number=quiz.number,
        selected_key=chosen.key,
        selected_text=chosen.text,
        is_correct=is_correct,
        correct_key=correct_opt.key,
        correct_text=correct_opt.text,
        headline=headline,
        message=message,
        explanation=quiz.explanation,
    )
