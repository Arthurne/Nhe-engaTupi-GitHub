"""Repositório SQLAlchemy para consulta segura de ativos de áudio."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from nheengatupi.modules.audio.models import AudioAsset
from nheengatupi.modules.curation.workflow import apply_public_content_filter
from nheengatupi.modules.dictionary.models import DictionaryEntry, EverydayPhrase
from nheengatupi.modules.learning.models import Lesson, LessonStep, VocabularyWord


class AudioRepository:
    """Encapsula leitura de áudios respeitando status de validação editorial."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_public_audio_by_id(
        self,
        audio_id: uuid.UUID,
        *,
        include_demo: bool = False,
    ) -> AudioAsset | None:
        """Retorna áudio somente se validado (ou demonstrativo se habilitado)."""
        stmt = select(AudioAsset).where(AudioAsset.id == audio_id)
        stmt = apply_public_content_filter(stmt, AudioAsset, include_demo=include_demo)
        return self._db.scalar(stmt)

    def is_exclusively_premium(self, audio_id: uuid.UUID) -> bool:
        """Indica se o áudio pertence apenas a lições Premium e não a conteúdo gratuito."""
        has_premium_lesson = (
            self._db.scalar(
                select(Lesson.id)
                .outerjoin(LessonStep, LessonStep.lesson_id == Lesson.id)
                .outerjoin(VocabularyWord, VocabularyWord.lesson_id == Lesson.id)
                .where(
                    Lesson.is_premium.is_(True),
                    (LessonStep.audio_id == audio_id) | (VocabularyWord.audio_id == audio_id),
                )
                .limit(1)
            )
            is not None
        )
        if not has_premium_lesson:
            return False

        has_free_lesson = (
            self._db.scalar(
                select(Lesson.id)
                .outerjoin(LessonStep, LessonStep.lesson_id == Lesson.id)
                .outerjoin(VocabularyWord, VocabularyWord.lesson_id == Lesson.id)
                .where(
                    Lesson.is_premium.is_(False),
                    (LessonStep.audio_id == audio_id) | (VocabularyWord.audio_id == audio_id),
                )
                .limit(1)
            )
            is not None
        )
        if has_free_lesson:
            return False

        has_free_dict = (
            self._db.scalar(
                select(DictionaryEntry.id)
                .where(DictionaryEntry.audio_id == audio_id)
                .limit(1)
            )
            is not None
        )
        has_free_phrase = (
            self._db.scalar(
                select(EverydayPhrase.id)
                .where(EverydayPhrase.audio_id == audio_id)
                .limit(1)
            )
            is not None
        )
        return not (has_free_dict or has_free_phrase)
