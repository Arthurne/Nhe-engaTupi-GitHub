"""Repositório SQLAlchemy para módulos, lições, etapas e vocabulário."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from nheengatupi.modules.curation.workflow import apply_public_content_filter
from nheengatupi.modules.learning.models import (
    LearningModule,
    Lesson,
    LessonStep,
    VocabularyWord,
)
from nheengatupi.shared.enums import ValidationStatus


class LearningRepository:
    """Consulta módulos, lições e vocabulário garantindo bloqueio de não validados."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def list_public_modules(self, *, include_demo: bool = False) -> list[LearningModule]:
        """Lista módulos de aprendizagem publicados ordenados."""
        stmt = select(LearningModule).order_by(
            LearningModule.display_order.asc(),
            LearningModule.title.asc(),
        )
        stmt = apply_public_content_filter(stmt, LearningModule, include_demo=include_demo)
        return list(self._db.scalars(stmt).all())

    def list_public_lessons(
        self,
        *,
        include_demo: bool = False,
        module_slug: str | None = None,
    ) -> list[Lesson]:
        """Lista lições disponíveis ordenadas por progressão didática."""
        stmt = (
            select(Lesson)
            .options(joinedload(Lesson.module))
            .order_by(Lesson.level_order.asc(), Lesson.title.asc())
        )
        stmt = apply_public_content_filter(stmt, Lesson, include_demo=include_demo)
        if module_slug:
            stmt = stmt.join(Lesson.module).where(LearningModule.slug == module_slug)
        return list(self._db.scalars(stmt).unique().all())

    def get_public_lesson_by_slug(
        self,
        slug: str,
        *,
        include_demo: bool = False,
    ) -> Lesson | None:
        """Retorna lição visível ao público com módulo e etapas carregadas."""
        stmt = (
            select(Lesson)
            .options(
                joinedload(Lesson.module),
                joinedload(Lesson.steps).joinedload(LessonStep.audio),
            )
            .where(Lesson.slug == slug)
        )
        stmt = apply_public_content_filter(stmt, Lesson, include_demo=include_demo)
        return self._db.scalar(stmt)

    def list_public_vocabulary_for_lesson(
        self,
        lesson_id: uuid.UUID,
        *,
        include_demo: bool = False,
    ) -> list[VocabularyWord]:
        """Retorna palavras validadas da lição com áudios associados."""
        stmt = (
            select(VocabularyWord)
            .options(joinedload(VocabularyWord.audio))
            .where(VocabularyWord.lesson_id == lesson_id)
            .order_by(VocabularyWord.word_tupi.asc())
        )
        stmt = apply_public_content_filter(stmt, VocabularyWord, include_demo=include_demo)
        return list(self._db.scalars(stmt).unique().all())

    def get_by_slug_any_status(self, slug: str) -> Lesson | None:
        """Verifica existência de slug antes de criar rascunho."""
        stmt = select(Lesson).where(Lesson.slug == slug)
        return self._db.scalar(stmt)

    def create_draft_lesson(
        self,
        *,
        slug: str,
        title: str,
        summary: str,
        category: str,
        level_order: int,
        source_reference: str,
        usage_context: str,
        linguistic_variant: str | None,
    ) -> Lesson:
        """Cria lição obrigatoriamente em Rascunho para revisão editorial."""
        lesson = Lesson(
            slug=slug,
            title=title,
            summary=summary,
            category=category,
            level_order=level_order,
            source_reference=source_reference,
            usage_context=usage_context,
            linguistic_variant=linguistic_variant,
            validation_status=ValidationStatus.RASCUNHO,
            validated_by=None,
            validated_at=None,
            is_demo_data=False,
        )
        self._db.add(lesson)
        self._db.flush()
        return lesson

    @staticmethod
    def filter_visible_steps(
        steps: list[LessonStep],
        *,
        include_demo: bool = False,
    ) -> list[LessonStep]:
        """Filtra apenas etapas validadas (ou demonstrativas se explicitamente habilitado)."""
        visible: list[LessonStep] = []
        for step in steps:
            is_valid_auth = (
                step.validation_status == ValidationStatus.VALIDADO and not step.is_demo_data
            )
            is_allowed_demo = include_demo and step.is_demo_data
            if is_valid_auth or is_allowed_demo:
                visible.append(step)
        return sorted(visible, key=lambda item: item.step_order)
