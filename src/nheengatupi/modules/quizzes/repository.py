"""Repositório SQLAlchemy para banco de questões e tentativas de quiz."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from nheengatupi.modules.curation.workflow import apply_public_content_filter
from nheengatupi.modules.learning.models import Lesson
from nheengatupi.modules.quizzes.models import (
    QuizAnswerRecord,
    QuizAttempt,
    QuizAttemptStatus,
    QuizOption,
    QuizQuestion,
)
from nheengatupi.shared.enums import ValidationStatus
from nheengatupi.shared.mixins import utc_now


class QuizRepository:
    """Encapsula consultas de questões validadas e tentativas privadas."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def list_public_questions_for_lesson(
        self,
        lesson_id: uuid.UUID,
        *,
        include_demo: bool = False,
    ) -> list[QuizQuestion]:
        """Retorna questões publicáveis da lição com suas alternativas."""
        stmt = (
            select(QuizQuestion)
            .options(joinedload(QuizQuestion.options))
            .where(QuizQuestion.lesson_id == lesson_id)
            .order_by(QuizQuestion.question_order.asc())
        )
        stmt = apply_public_content_filter(stmt, QuizQuestion, include_demo=include_demo)
        return list(self._db.scalars(stmt).unique().all())

    def list_lessons_with_public_quizzes(self, *, include_demo: bool = False) -> list[Lesson]:
        """Lista lições publicadas que possuem ao menos uma questão validada."""
        q_subq = select(QuizQuestion.lesson_id).distinct()
        q_subq = apply_public_content_filter(q_subq, QuizQuestion, include_demo=include_demo)
        stmt = (
            select(Lesson)
            .where(Lesson.id.in_(q_subq))
            .order_by(Lesson.level_order.asc(), Lesson.title.asc())
        )
        stmt = apply_public_content_filter(stmt, Lesson, include_demo=include_demo)
        return list(self._db.scalars(stmt).all())

    def get_active_attempt(
        self,
        *,
        user_id: uuid.UUID,
        lesson_id: uuid.UUID,
    ) -> QuizAttempt | None:
        """Retorna tentativa em andamento do usuário para a lição."""
        stmt = (
            select(QuizAttempt)
            .options(joinedload(QuizAttempt.answers))
            .where(
                QuizAttempt.user_id == user_id,
                QuizAttempt.lesson_id == lesson_id,
                QuizAttempt.status == QuizAttemptStatus.IN_PROGRESS,
            )
            .order_by(QuizAttempt.attempt_number.desc())
        )
        return self._db.scalar(stmt)

    def get_attempt_for_user(
        self,
        *,
        attempt_id: uuid.UUID,
        user_id: uuid.UUID,
        lesson_id: uuid.UUID,
    ) -> QuizAttempt | None:
        """Busca tentativa específica filtrando estritamente pelo dono e pela lição."""
        stmt = (
            select(QuizAttempt)
            .options(joinedload(QuizAttempt.answers))
            .where(
                QuizAttempt.id == attempt_id,
                QuizAttempt.user_id == user_id,
                QuizAttempt.lesson_id == lesson_id,
            )
        )
        return self._db.scalar(stmt)

    def get_next_attempt_number(self, *, user_id: uuid.UUID, lesson_id: uuid.UUID) -> int:
        """Calcula número sequencial da próxima tentativa do usuário na lição."""
        stmt = select(func.max(QuizAttempt.attempt_number)).where(
            QuizAttempt.user_id == user_id,
            QuizAttempt.lesson_id == lesson_id,
        )
        current_max = self._db.scalar(stmt)
        return int(current_max or 0) + 1

    def create_attempt(
        self,
        *,
        user_id: uuid.UUID,
        lesson_id: uuid.UUID,
        total_questions: int,
    ) -> QuizAttempt:
        """Inicia nova tentativa em andamento no banco."""
        next_num = self.get_next_attempt_number(user_id=user_id, lesson_id=lesson_id)
        attempt = QuizAttempt(
            user_id=user_id,
            lesson_id=lesson_id,
            attempt_number=next_num,
            status=QuizAttemptStatus.IN_PROGRESS,
            total_questions=total_questions,
            correct_answers=0,
            score_percent=0,
        )
        self._db.add(attempt)
        self._db.flush()
        return attempt

    def upsert_answer_record(
        self,
        *,
        attempt_id: uuid.UUID,
        question_id: uuid.UUID,
        selected_option_id: uuid.UUID,
        is_correct: bool,
    ) -> QuizAnswerRecord:
        """Registra ou atualiza resposta da questão na tentativa atual."""
        stmt = select(QuizAnswerRecord).where(
            QuizAnswerRecord.attempt_id == attempt_id,
            QuizAnswerRecord.question_id == question_id,
        )
        record = self._db.scalar(stmt)
        if record is None:
            record = QuizAnswerRecord(
                attempt_id=attempt_id,
                question_id=question_id,
                selected_option_id=selected_option_id,
                is_correct=is_correct,
                attempt_count=1,
            )
            self._db.add(record)
        else:
            record.selected_option_id = selected_option_id
            record.is_correct = is_correct
            record.attempt_count += 1
        self._db.flush()
        return record

    def finalize_attempt(
        self,
        attempt: QuizAttempt,
        *,
        total_questions: int,
        correct_answers: int,
        score_percent: int,
    ) -> QuizAttempt:
        """Finaliza tentativa com pontuação calculada exclusivamente no backend."""
        attempt.status = QuizAttemptStatus.COMPLETED
        attempt.total_questions = total_questions
        attempt.correct_answers = correct_answers
        attempt.score_percent = score_percent
        attempt.completed_at = utc_now()
        self._db.flush()
        return attempt

    def list_user_attempts_for_lesson(
        self,
        *,
        user_id: uuid.UUID,
        lesson_id: uuid.UUID,
    ) -> list[QuizAttempt]:
        """Lista tentativas concluídas anteriores do usuário nesta lição."""
        stmt = (
            select(QuizAttempt)
            .where(
                QuizAttempt.user_id == user_id,
                QuizAttempt.lesson_id == lesson_id,
                QuizAttempt.status == QuizAttemptStatus.COMPLETED,
            )
            .order_by(QuizAttempt.attempt_number.desc())
        )
        return list(self._db.scalars(stmt).all())

    def create_draft_question(
        self,
        *,
        lesson_id: uuid.UUID,
        prompt: str,
        explanation_text: str,
        options: list[tuple[str, bool]],
        source_reference: str,
        usage_context: str,
    ) -> QuizQuestion:
        """Cria questão de quiz em estado Rascunho para revisão posterior."""
        max_order = self._db.scalar(
            select(func.max(QuizQuestion.question_order)).where(
                QuizQuestion.lesson_id == lesson_id
            )
        )
        question = QuizQuestion(
            lesson_id=lesson_id,
            question_order=int(max_order or 0) + 1,
            prompt=prompt,
            explanation_text=explanation_text,
            source_reference=source_reference,
            usage_context=usage_context,
            validation_status=ValidationStatus.RASCUNHO,
            validated_by=None,
            validated_at=None,
            is_demo_data=False,
        )
        self._db.add(question)
        self._db.flush()
        for idx, (text, is_correct) in enumerate(options, start=1):
            self._db.add(
                QuizOption(
                    question_id=question.id,
                    option_order=idx,
                    option_text=text,
                    is_correct=is_correct,
                )
            )
        self._db.flush()
        return question
