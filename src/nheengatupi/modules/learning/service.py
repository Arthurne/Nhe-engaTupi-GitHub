"""Serviço de regras de negócio para módulos, lições, retomada, conclusão e áudio (US01/US04)."""

import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings
from nheengatupi.core.exceptions import AuthorizationError, ConflictError, NotFoundError
from nheengatupi.modules.audio.service import AudioPlaybackInfo, AudioService
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.learning.models import (
    LearningModule,
    Lesson,
    LessonStep,
    VocabularyWord,
)
from nheengatupi.modules.learning.repository import LearningRepository
from nheengatupi.modules.learning.schemas import LessonDraftInput
from nheengatupi.modules.premium.service import PremiumService
from nheengatupi.modules.progress.models import LessonProgressStatus, UserLessonProgress
from nheengatupi.modules.progress.service import ProgressService


@dataclass(frozen=True)
class VocabularyWithAudio:
    """Palavra de vocabulário acompanhada do estado seguro de áudio."""

    word: VocabularyWord
    audio_info: AudioPlaybackInfo


@dataclass(frozen=True)
class LessonsCatalogResult:
    """Listagem de módulos, lições e progresso individual opcional."""

    modules: list[LearningModule]
    lessons: list[Lesson]
    selected_module_slug: str | None
    progress_by_lesson_id: dict[uuid.UUID, UserLessonProgress]


@dataclass(frozen=True)
class LessonDetailResult:
    """Resultado completo de navegação, áudio, vocabulário e retomada de uma lição."""

    lesson: Lesson
    steps: list[LessonStep]
    active_step: LessonStep | None
    step_audio_info: AudioPlaybackInfo | None
    vocabulary_items: list[VocabularyWithAudio]
    current_index: int
    total_steps: int
    prev_step_num: int | None
    next_step_num: int | None
    lesson_progress: UserLessonProgress | None
    resumed_from_step: int | None


class LearningService:
    """Coordena listagem, leitura progressiva, retomada e conclusão de lições."""

    def __init__(self, db: Session, settings: Settings) -> None:
        self._db = db
        self._repo = LearningRepository(db)
        self._audio_service = AudioService(db=db, settings=settings)
        self._progress_service = ProgressService(db=db, settings=settings)
        self._premium_service = PremiumService(db=db)
        self._include_demo = settings.enable_demo_content

    def list_catalog(
        self,
        *,
        user: User | None = None,
        module_slug: str | None = None,
    ) -> LessonsCatalogResult:
        """Retorna módulos, lições disponíveis e mapa de progresso para usuário autenticado."""
        modules = self._repo.list_public_modules(include_demo=self._include_demo)
        lessons = self._repo.list_public_lessons(
            include_demo=self._include_demo,
            module_slug=module_slug,
        )
        progress_map = (
            self._progress_service.get_user_progress_map(user.id) if user is not None else {}
        )
        return LessonsCatalogResult(
            modules=modules,
            lessons=lessons,
            selected_module_slug=module_slug,
            progress_by_lesson_id=progress_map,
        )

    def get_lesson_detail(
        self,
        slug: str,
        *,
        step_num: int | None = None,
        user: User | None = None,
        record_visit: bool = False,
    ) -> LessonDetailResult:
        """Carrega lição, resolve retomada automática e avalia áudios associados."""
        lesson = self._repo.get_public_lesson_by_slug(slug, include_demo=self._include_demo)
        if lesson is None:
            raise NotFoundError("A lição solicitada não está disponível.")

        if lesson.is_premium and not self._premium_service.user_has_premium_access(user):
            raise AuthorizationError(
                "Esta lição faz parte dos conteúdos Premium. "
                "As lições básicas gratuitas continuam disponíveis sem assinatura."
            )

        steps = self._repo.filter_visible_steps(lesson.steps, include_demo=self._include_demo)
        vocab_rows = self._repo.list_public_vocabulary_for_lesson(
            lesson.id,
            include_demo=self._include_demo,
        )
        vocabulary_items = [
            VocabularyWithAudio(
                word=word,
                audio_info=self._audio_service.evaluate_audio_for_display(
                    word.audio,
                    fallback_written_term=word.word_tupi,
                ),
            )
            for word in vocab_rows
        ]

        existing_progress = (
            self._progress_service.get_lesson_progress(user_id=user.id, lesson_id=lesson.id)
            if user is not None
            else None
        )

        total = len(steps)
        if total == 0:
            return LessonDetailResult(
                lesson=lesson,
                steps=[],
                active_step=None,
                step_audio_info=None,
                vocabulary_items=vocabulary_items,
                current_index=0,
                total_steps=0,
                prev_step_num=None,
                next_step_num=None,
                lesson_progress=existing_progress,
                resumed_from_step=None,
            )

        resumed_from: int | None = None
        if step_num is None:
            if (
                existing_progress is not None
                and existing_progress.status == LessonProgressStatus.IN_PROGRESS
                and existing_progress.last_step_order > 1
            ):
                target_step = existing_progress.last_step_order
                resumed_from = min(target_step, total)
            else:
                target_step = 1
        else:
            target_step = step_num

        bounded_index = min(max(target_step, 1), total)
        active_step = steps[bounded_index - 1]

        if record_visit and user is not None:
            existing_progress = self._progress_service.record_lesson_visit(
                user_id=user.id,
                lesson_id=lesson.id,
                step_order=bounded_index,
                lesson_title=lesson.title,
            )

        step_audio_info: AudioPlaybackInfo | None = None
        if active_step.audio is not None or active_step.tupi_term:
            step_audio_info = self._audio_service.evaluate_audio_for_display(
                active_step.audio,
                fallback_written_term=active_step.tupi_term or active_step.title,
            )

        prev_num = bounded_index - 1 if bounded_index > 1 else None
        next_num = bounded_index + 1 if bounded_index < total else None

        return LessonDetailResult(
            lesson=lesson,
            steps=steps,
            active_step=active_step,
            step_audio_info=step_audio_info,
            vocabulary_items=vocabulary_items,
            current_index=bounded_index,
            total_steps=total,
            prev_step_num=prev_num,
            next_step_num=next_num,
            lesson_progress=existing_progress,
            resumed_from_step=resumed_from,
        )

    def complete_lesson(self, slug: str, *, user: User) -> UserLessonProgress:
        """Marca lição como concluída para o estudante autenticado."""
        detail = self.get_lesson_detail(slug, step_num=1, user=user, record_visit=False)
        return self._progress_service.complete_lesson(
            user_id=user.id,
            lesson_id=detail.lesson.id,
            total_steps=detail.total_steps,
            lesson_title=detail.lesson.title,
        )

    def create_draft_lesson(self, payload: LessonDraftInput) -> Lesson:
        """Cadastra nova lição em Rascunho para revisão editorial posterior."""
        if self._repo.get_by_slug_any_status(payload.slug) is not None:
            raise ConflictError("Já existe uma lição cadastrada com este slug.")
        lesson = self._repo.create_draft_lesson(
            slug=payload.slug,
            title=payload.title.strip(),
            summary=payload.summary.strip(),
            category=payload.category.strip(),
            level_order=payload.level_order,
            source_reference=payload.source_reference.strip(),
            usage_context=payload.usage_context.strip(),
            linguistic_variant=(
                payload.linguistic_variant.strip() if payload.linguistic_variant else None
            ),
        )
        self._db.commit()
        return lesson
