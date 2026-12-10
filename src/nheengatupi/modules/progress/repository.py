"""Repositório SQLAlchemy para progresso privado, revisões e histórico (US05, US06)."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from nheengatupi.modules.curation.workflow import apply_public_content_filter
from nheengatupi.modules.learning.models import Lesson, VocabularyWord
from nheengatupi.modules.progress.models import (
    LessonProgressStatus,
    ReviewTargetType,
    UserActivityEvent,
    UserContentReview,
    UserLessonProgress,
)
from nheengatupi.modules.quizzes.models import QuizAttempt, QuizAttemptStatus
from nheengatupi.shared.mixins import utc_now


class ProgressRepository:
    """Garante isolamento estrito por user_id em progresso, revisão e histórico."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_lesson_progress(
        self,
        *,
        user_id: uuid.UUID,
        lesson_id: uuid.UUID,
    ) -> UserLessonProgress | None:
        """Retorna progresso de uma lição para o usuário informado."""
        stmt = select(UserLessonProgress).where(
            UserLessonProgress.user_id == user_id,
            UserLessonProgress.lesson_id == lesson_id,
        )
        return self._db.scalar(stmt)

    def get_user_progress_map(self, user_id: uuid.UUID) -> dict[uuid.UUID, UserLessonProgress]:
        """Mapeia lesson_id -> progresso para o usuário autenticado."""
        stmt = select(UserLessonProgress).where(UserLessonProgress.user_id == user_id)
        rows = self._db.scalars(stmt).all()
        return {row.lesson_id: row for row in rows}

    def list_user_lesson_progress(
        self,
        user_id: uuid.UUID,
        *,
        include_demo: bool = False,
    ) -> list[UserLessonProgress]:
        """Lista registros de lições publicadas do usuário evitando links quebrados."""
        stmt = (
            select(UserLessonProgress)
            .join(UserLessonProgress.lesson)
            .options(joinedload(UserLessonProgress.lesson))
            .where(UserLessonProgress.user_id == user_id)
            .order_by(UserLessonProgress.updated_at.desc())
        )
        stmt = apply_public_content_filter(stmt, Lesson, include_demo=include_demo)
        return list(self._db.scalars(stmt).unique().all())

    def count_public_lessons(self, *, include_demo: bool = False) -> int:
        """Conta total de lições publicadas para cálculo de evolução."""
        stmt = select(func.count()).select_from(Lesson)
        stmt = apply_public_content_filter(stmt, Lesson, include_demo=include_demo)
        return int(self._db.scalar(stmt) or 0)

    def list_completed_quizzes(self, user_id: uuid.UUID) -> list[QuizAttempt]:
        """Lista tentativas concluídas de quizzes pertencentes ao usuário."""
        stmt = (
            select(QuizAttempt)
            .options(joinedload(QuizAttempt.lesson))
            .where(
                QuizAttempt.user_id == user_id,
                QuizAttempt.status == QuizAttemptStatus.COMPLETED,
            )
            .order_by(QuizAttempt.completed_at.desc())
        )
        return list(self._db.scalars(stmt).unique().all())

    def list_activity_events(
        self,
        user_id: uuid.UUID,
        *,
        limit: int = 30,
    ) -> list[UserActivityEvent]:
        """Lista eventos recentes do histórico individual."""
        stmt = (
            select(UserActivityEvent)
            .where(UserActivityEvent.user_id == user_id)
            .order_by(UserActivityEvent.occurred_at.desc())
            .limit(limit)
        )
        return list(self._db.scalars(stmt).all())

    def add_activity_event(
        self,
        *,
        user_id: uuid.UUID,
        event_type: str,
        description: str,
        lesson_id: uuid.UUID | None = None,
    ) -> UserActivityEvent:
        """Registra evento no histórico cronológico do usuário."""
        event = UserActivityEvent(
            user_id=user_id,
            event_type=event_type,
            lesson_id=lesson_id,
            description=description,
        )
        self._db.add(event)
        self._db.flush()
        return event

    def upsert_lesson_visit(
        self,
        *,
        user_id: uuid.UUID,
        lesson_id: uuid.UUID,
        step_order: int,
    ) -> tuple[UserLessonProgress, bool]:
        """Registra ou atualiza última etapa visitada; retorna (registro, é_novo)."""
        record = self.get_lesson_progress(user_id=user_id, lesson_id=lesson_id)
        created = False
        if record is None:
            record = UserLessonProgress(
                user_id=user_id,
                lesson_id=lesson_id,
                status=LessonProgressStatus.IN_PROGRESS,
                last_step_order=max(step_order, 1),
            )
            self._db.add(record)
            created = True
        else:
            record.last_step_order = max(record.last_step_order, step_order, 1)
        self._db.flush()
        return record, created

    def mark_lesson_completed(
        self,
        *,
        user_id: uuid.UUID,
        lesson_id: uuid.UUID,
        total_steps: int,
    ) -> tuple[UserLessonProgress, bool]:
        """Marca lição como concluída; retorna (registro, recém_concluída)."""
        record = self.get_lesson_progress(user_id=user_id, lesson_id=lesson_id)
        now = utc_now()
        newly_completed = False
        if record is None:
            record = UserLessonProgress(
                user_id=user_id,
                lesson_id=lesson_id,
                status=LessonProgressStatus.COMPLETED,
                last_step_order=max(total_steps, 1),
                completed_at=now,
            )
            self._db.add(record)
            newly_completed = True
        else:
            if record.status != LessonProgressStatus.COMPLETED:
                newly_completed = True
            record.status = LessonProgressStatus.COMPLETED
            record.last_step_order = max(record.last_step_order, total_steps, 1)
            if record.completed_at is None:
                record.completed_at = now
        self._db.flush()
        return record, newly_completed

    def get_studied_vocabulary_word_by_id(
        self,
        *,
        user_id: uuid.UUID,
        word_id: uuid.UUID,
        include_demo: bool = False,
    ) -> VocabularyWord | None:
        """Valida em consulta única se uma palavra pertence às lições estudadas do usuário."""
        stmt = (
            select(VocabularyWord)
            .join(
                UserLessonProgress,
                UserLessonProgress.lesson_id == VocabularyWord.lesson_id,
            )
            .where(
                UserLessonProgress.user_id == user_id,
                VocabularyWord.id == word_id,
            )
        )
        stmt = apply_public_content_filter(stmt, VocabularyWord, include_demo=include_demo)
        return self._db.scalar(stmt)

    def list_studied_vocabulary_words(
        self,
        lesson_ids: list[uuid.UUID],
        *,
        include_demo: bool = False,
    ) -> list[VocabularyWord]:
        """Retorna palavras validadas pertencentes às lições estudadas pelo usuário."""
        if not lesson_ids:
            return []
        stmt = (
            select(VocabularyWord)
            .options(joinedload(VocabularyWord.audio), joinedload(VocabularyWord.lesson))
            .where(VocabularyWord.lesson_id.in_(lesson_ids))
            .order_by(VocabularyWord.word_tupi.asc())
        )
        stmt = apply_public_content_filter(stmt, VocabularyWord, include_demo=include_demo)
        return list(self._db.scalars(stmt).unique().all())

    def get_user_reviews_map(
        self,
        user_id: uuid.UUID,
    ) -> dict[tuple[ReviewTargetType, uuid.UUID], UserContentReview]:
        """Mapeia (target_type, target_id) -> registro de revisão do usuário."""
        stmt = select(UserContentReview).where(UserContentReview.user_id == user_id)
        rows = self._db.scalars(stmt).all()
        return {(row.target_type, row.target_id): row for row in rows}

    def record_content_review(
        self,
        *,
        user_id: uuid.UUID,
        target_type: ReviewTargetType,
        target_id: uuid.UUID,
    ) -> UserContentReview:
        """Registra ou incrementa contagem de revisão para conteúdo estudado."""
        stmt = select(UserContentReview).where(
            UserContentReview.user_id == user_id,
            UserContentReview.target_type == target_type,
            UserContentReview.target_id == target_id,
        )
        review = self._db.scalar(stmt)
        now = utc_now()
        if review is None:
            review = UserContentReview(
                user_id=user_id,
                target_type=target_type,
                target_id=target_id,
                review_count=1,
                last_reviewed_at=now,
            )
            self._db.add(review)
        else:
            review.review_count += 1
            review.last_reviewed_at = now
        self._db.flush()
        return review
