"""Repositório SQLAlchemy para pacotes offline e reconciliação por usuário (US07)."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from nheengatupi.modules.curation.models import ValidationStatus
from nheengatupi.modules.curation.workflow import apply_public_content_filter
from nheengatupi.modules.learning.models import Lesson, LessonStep, VocabularyWord
from nheengatupi.modules.offline.models import OfflinePackageLog
from nheengatupi.shared.mixins import utc_now


class OfflineRepository:
    """Persistência de logs offline e leitura de conteúdos validados empacotáveis."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def list_eligible_lessons(self, *, include_demo: bool = False) -> list[Lesson]:
        """Lista lições publicadas e compatíveis com estudo offline (com carregamento ansioso)."""
        stmt = (
            select(Lesson)
            .options(
                joinedload(Lesson.module),
                joinedload(Lesson.steps).joinedload(LessonStep.audio),
                joinedload(Lesson.vocabulary_words).joinedload(VocabularyWord.audio),
            )
            .where(
                Lesson.offline_compatible.is_(True),
                Lesson.validation_status == ValidationStatus.VALIDADO,
            )
            .order_by(Lesson.level_order.asc(), Lesson.title.asc())
        )
        stmt = apply_public_content_filter(stmt, Lesson, include_demo=include_demo)
        return list(self._db.scalars(stmt).unique().all())

    def get_lesson_with_contents(self, lesson_id: uuid.UUID) -> Lesson | None:
        """Busca lição com módulo, etapas, vocabulário e áudios carregados."""
        stmt = (
            select(Lesson)
            .options(
                joinedload(Lesson.module),
                joinedload(Lesson.steps).joinedload(LessonStep.audio),
                joinedload(Lesson.vocabulary_words).joinedload(VocabularyWord.audio),
            )
            .where(Lesson.id == lesson_id)
        )
        return self._db.scalars(stmt).unique().first()

    def list_active_logs_for_user(self, user_id: uuid.UUID) -> list[OfflinePackageLog]:
        """Lista logs de pacotes baixados e ativos do usuário autenticado."""
        stmt = (
            select(OfflinePackageLog)
            .options(joinedload(OfflinePackageLog.lesson))
            .where(
                OfflinePackageLog.user_id == user_id,
                OfflinePackageLog.is_active.is_(True),
            )
            .order_by(OfflinePackageLog.downloaded_at.desc())
        )
        return list(self._db.scalars(stmt).unique().all())

    def get_log_for_user_lesson(
        self,
        *,
        user_id: uuid.UUID,
        lesson_id: uuid.UUID,
    ) -> OfflinePackageLog | None:
        """Busca registro offline de uma lição específica para o usuário."""
        stmt = select(OfflinePackageLog).where(
            OfflinePackageLog.user_id == user_id,
            OfflinePackageLog.lesson_id == lesson_id,
        )
        return self._db.scalar(stmt)

    def upsert_download_log(
        self,
        *,
        user_id: uuid.UUID,
        lesson_id: uuid.UUID,
        content_version: str,
        package_size_bytes: int,
    ) -> OfflinePackageLog:
        """Registra confirmação de pacote offline após armazenamento local concluído."""
        now = utc_now()
        log = self.get_log_for_user_lesson(user_id=user_id, lesson_id=lesson_id)
        if log is None:
            log = OfflinePackageLog(
                user_id=user_id,
                lesson_id=lesson_id,
                content_version=content_version,
                package_size_bytes=package_size_bytes,
                is_active=True,
                downloaded_at=now,
                removed_at=None,
            )
            self._db.add(log)
        else:
            log.content_version = content_version
            log.package_size_bytes = package_size_bytes
            log.is_active = True
            log.downloaded_at = now
            log.removed_at = None
        self._db.flush()
        return log

    def mark_removed(self, *, user_id: uuid.UUID, lesson_id: uuid.UUID) -> OfflinePackageLog | None:
        """Marca pacote offline como removido do dispositivo."""
        log = self.get_log_for_user_lesson(user_id=user_id, lesson_id=lesson_id)
        if log is None:
            return None
        log.is_active = False
        log.removed_at = utc_now()
        self._db.flush()
        return log

    def mark_synced(self, *, user_id: uuid.UUID, lesson_id: uuid.UUID) -> None:
        """Atualiza timestamp da última sincronização quando existir log registrado."""
        log = self.get_log_for_user_lesson(user_id=user_id, lesson_id=lesson_id)
        if log is not None:
            log.last_synced_at = utc_now()
            self._db.flush()
