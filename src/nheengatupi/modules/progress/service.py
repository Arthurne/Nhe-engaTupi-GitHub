"""Serviço de regras de negócio para progresso individual e revisão privada (US05/US06)."""

import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.exceptions import AuthorizationError, NotFoundError
from nheengatupi.modules.audio.service import AudioPlaybackInfo, AudioService
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.gamification.service import GamificationService
from nheengatupi.modules.learning.models import VocabularyWord
from nheengatupi.modules.progress.models import (
    LessonProgressStatus,
    ReviewTargetType,
    UserActivityEvent,
    UserContentReview,
    UserLessonProgress,
)
from nheengatupi.modules.progress.repository import ProgressRepository
from nheengatupi.modules.quizzes.models import QuizAttempt


@dataclass(frozen=True)
class ProgressDashboardResult:
    """Dados consolidados e privados do painel de progresso do usuário (US05)."""

    completed_lessons: list[UserLessonProgress]
    in_progress_lessons: list[UserLessonProgress]
    completed_quizzes: list[QuizAttempt]
    activity_events: list[UserActivityEvent]
    total_published_lessons: int
    completion_percent: int
    average_quiz_percent: int | None
    total_reviews: int
    is_sharing_enabled: bool


@dataclass(frozen=True)
class ReviewLessonItem:
    """Lição disponível para revisão com contagem e data da última revisão."""

    progress: UserLessonProgress
    review: UserContentReview | None


@dataclass(frozen=True)
class ReviewWordItem:
    """Palavra estudada para revisão com estado de áudio e revisão."""

    word: VocabularyWord
    audio_info: AudioPlaybackInfo
    review: UserContentReview | None


@dataclass(frozen=True)
class ReviewAreaResult:
    """Visão privada da área de revisão de lições e palavras estudadas (US06)."""

    lesson_items: list[ReviewLessonItem]
    word_items: list[ReviewWordItem]


class ProgressService:
    """Coordena gravação, histórico e consulta privada de progresso e revisão."""

    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self._db = db
        self._settings = settings or get_settings()
        self._repo = ProgressRepository(db)
        self._audio_service = AudioService(db=db, settings=self._settings)
        self._gamification_service = GamificationService(db=db)

    def get_lesson_progress(
        self,
        *,
        user_id: uuid.UUID,
        lesson_id: uuid.UUID,
    ) -> UserLessonProgress | None:
        """Obtém estado atual da lição para o usuário."""
        return self._repo.get_lesson_progress(user_id=user_id, lesson_id=lesson_id)

    def get_user_progress_map(self, user_id: uuid.UUID) -> dict[uuid.UUID, UserLessonProgress]:
        """Retorna mapa de progresso indexado por lesson_id."""
        return self._repo.get_user_progress_map(user_id)

    def record_lesson_visit(
        self,
        *,
        user_id: uuid.UUID,
        lesson_id: uuid.UUID,
        step_order: int,
        lesson_title: str | None = None,
        commit: bool = True,
    ) -> UserLessonProgress:
        """Persiste última etapa visitada e registra início no histórico."""
        record, created = self._repo.upsert_lesson_visit(
            user_id=user_id,
            lesson_id=lesson_id,
            step_order=step_order,
        )
        if created:
            label = lesson_title or "Lição"
            self._repo.add_activity_event(
                user_id=user_id,
                event_type="lesson_started",
                lesson_id=lesson_id,
                description=f"Iniciou o estudo da lição: {label}",
            )
        if commit:
            self._db.commit()
        return record

    def complete_lesson(
        self,
        *,
        user_id: uuid.UUID,
        lesson_id: uuid.UUID,
        total_steps: int,
        lesson_title: str | None = None,
        commit: bool = True,
    ) -> UserLessonProgress:
        """Registra conclusão da lição e evento único no histórico."""
        record, newly_completed = self._repo.mark_lesson_completed(
            user_id=user_id,
            lesson_id=lesson_id,
            total_steps=total_steps,
        )
        label = lesson_title or "Lição"
        if newly_completed:
            self._repo.add_activity_event(
                user_id=user_id,
                event_type="lesson_completed",
                lesson_id=lesson_id,
                description=f"Concluiu a lição: {label}",
            )
        self._gamification_service.award_points(
            user_id=user_id,
            source_type="lesson_completed",
            source_id=lesson_id,
            points=10,
            reason=f"Lição concluída: {label}",
        )
        if commit:
            self._db.commit()
        return record

    def record_quiz_completion_event(
        self,
        *,
        user_id: uuid.UUID,
        lesson_id: uuid.UUID,
        lesson_title: str,
        correct_answers: int,
        total_questions: int,
        attempt_number: int,
        attempt_id: uuid.UUID | None = None,
    ) -> None:
        """Registra evento privado de conclusão de quiz e concede pontos transparentes."""
        self._repo.add_activity_event(
            user_id=user_id,
            event_type="quiz_completed",
            lesson_id=lesson_id,
            description=(
                f"Concluiu o quiz '{lesson_title}' (tentativa {attempt_number}: "
                f"{correct_answers}/{total_questions})"
            ),
        )
        if attempt_id is not None:
            self._gamification_service.award_points(
                user_id=user_id,
                source_type="quiz_completed",
                source_id=attempt_id,
                points=5,
                reason=f"Quiz concluído: {lesson_title} (tentativa #{attempt_number})",
            )
            if total_questions > 0 and correct_answers == total_questions:
                self._gamification_service.award_points(
                    user_id=user_id,
                    source_type="quiz_perfect_bonus",
                    source_id=attempt_id,
                    points=5,
                    reason=f"Acerto integral no quiz: {lesson_title}",
                )

    def get_dashboard(self, user: User) -> ProgressDashboardResult:
        """Monta painel individual e privado de progresso e histórico (US05 / UE01 / UE14)."""
        progress_rows = self._repo.list_user_lesson_progress(
            user.id,
            include_demo=self._settings.enable_demo_content,
        )
        completed = [
            row for row in progress_rows if row.status == LessonProgressStatus.COMPLETED
        ]
        in_progress = [
            row for row in progress_rows if row.status == LessonProgressStatus.IN_PROGRESS
        ]
        quizzes = self._repo.list_completed_quizzes(user.id)
        events = self._repo.list_activity_events(user.id)
        reviews_map = self._repo.get_user_reviews_map(user.id)

        total_published = self._repo.count_public_lessons(
            include_demo=self._settings.enable_demo_content
        )
        completion_percent = (
            min(100, round(len(completed) * 100 / total_published))
            if total_published > 0
            else 0
        )
        avg_quiz = (
            round(sum(attempt.score_percent for attempt in quizzes) / len(quizzes))
            if quizzes
            else None
        )
        total_reviews = sum(item.review_count for item in reviews_map.values())
        is_sharing = bool(
            user.privacy_preferences and user.privacy_preferences.allow_progress_sharing
        )

        return ProgressDashboardResult(
            completed_lessons=completed,
            in_progress_lessons=in_progress,
            completed_quizzes=quizzes,
            activity_events=events,
            total_published_lessons=total_published,
            completion_percent=completion_percent,
            average_quiz_percent=avg_quiz,
            total_reviews=total_reviews,
            is_sharing_enabled=is_sharing,
        )

    def get_review_area(self, user: User) -> ReviewAreaResult:
        """Lista lições e palavras já estudadas pelo usuário para revisão privada (US06)."""
        progress_rows = self._repo.list_user_lesson_progress(
            user.id,
            include_demo=self._settings.enable_demo_content,
        )
        reviews_map = self._repo.get_user_reviews_map(user.id)

        lesson_items = [
            ReviewLessonItem(
                progress=row,
                review=reviews_map.get((ReviewTargetType.LESSON, row.lesson_id)),
            )
            for row in progress_rows
            if row.lesson is not None
        ]

        studied_lesson_ids = [row.lesson_id for row in progress_rows]
        words = self._repo.list_studied_vocabulary_words(
            studied_lesson_ids,
            include_demo=self._settings.enable_demo_content,
        )
        word_items = [
            ReviewWordItem(
                word=word,
                audio_info=self._audio_service.evaluate_audio_for_display(
                    word.audio,
                    fallback_written_term=word.word_tupi,
                ),
                review=reviews_map.get((ReviewTargetType.VOCABULARY_WORD, word.id)),
            )
            for word in words
        ]
        return ReviewAreaResult(lesson_items=lesson_items, word_items=word_items)

    def mark_lesson_reviewed(self, *, user: User, lesson_id: uuid.UUID, lesson_title: str) -> int:
        """Registra revisão privada de uma lição estudada anteriormente."""
        progress = self._repo.get_lesson_progress(user_id=user.id, lesson_id=lesson_id)
        if progress is None:
            raise AuthorizationError("Você só pode revisar lições do seu próprio histórico.")
        review = self._repo.record_content_review(
            user_id=user.id,
            target_type=ReviewTargetType.LESSON,
            target_id=lesson_id,
        )
        self._repo.add_activity_event(
            user_id=user.id,
            event_type="lesson_reviewed",
            lesson_id=lesson_id,
            description=f"Revisou a lição: {lesson_title}",
        )
        self._gamification_service.award_points(
            user_id=user.id,
            source_type="content_reviewed",
            source_id=lesson_id,
            points=3,
            reason=f"Revisão de lição: {lesson_title}",
        )
        self._db.commit()
        return review.review_count

    def mark_word_reviewed(self, *, user: User, word_id: uuid.UUID) -> int:
        """Registra revisão privada de uma palavra de lição estudada pelo usuário."""
        target_word = self._repo.get_studied_vocabulary_word_by_id(
            user_id=user.id,
            word_id=word_id,
            include_demo=self._settings.enable_demo_content,
        )
        if target_word is None:
            raise NotFoundError("Palavra não encontrada no seu histórico de estudo.")
        review = self._repo.record_content_review(
            user_id=user.id,
            target_type=ReviewTargetType.VOCABULARY_WORD,
            target_id=word_id,
        )
        self._repo.add_activity_event(
            user_id=user.id,
            event_type="word_reviewed",
            lesson_id=target_word.lesson_id,
            description=f"Revisou a palavra: {target_word.word_tupi}",
        )
        self._gamification_service.award_points(
            user_id=user.id,
            source_type="content_reviewed",
            source_id=word_id,
            points=3,
            reason=f"Revisão de palavra: {target_word.word_tupi}",
        )
        self._db.commit()
        return review.review_count
