"""Testes unitários para Etapa 7: gamificação (US08), Premium (US10) e offline (US07)."""

import json
import uuid
from datetime import timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from nheengatupi.core.config import Settings
from nheengatupi.core.database import Base
from nheengatupi.core.exceptions import AuthorizationError, ValidationDomainError
from nheengatupi.core.security import hash_password
from nheengatupi.modules.audio.models import AudioAsset
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.gamification.schemas import StudyGoalUpdateInput
from nheengatupi.modules.gamification.service import GamificationService
from nheengatupi.modules.learning.models import LearningModule, Lesson, LessonStep, VocabularyWord
from nheengatupi.modules.offline.schemas import OfflineSyncItem
from nheengatupi.modules.offline.service import OfflineService
from nheengatupi.modules.premium.schemas import PremiumSubscribeInput
from nheengatupi.modules.premium.service import PremiumService
from nheengatupi.modules.progress.models import LessonProgressStatus
from nheengatupi.modules.progress.repository import ProgressRepository
from nheengatupi.shared.enums import UserRole, ValidationStatus
from nheengatupi.shared.mixins import utc_now


def _make_session(tmp_path) -> Session:
    db_path = tmp_path / "unit_etapa7.sqlite3"
    engine = create_engine(f"sqlite+pysqlite:///{db_path.as_posix()}", future=True)
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    return factory()


def _make_user(db: Session, email: str = "estudante.unit@example.com") -> User:
    user = User(
        email=email,
        display_name="Pessoa Estudante",
        password_hash=hash_password("SenhaForte!123"),
        role=UserRole.STUDENT,
        is_active=True,
    )
    db.add(user)
    db.commit()
    return user


def _make_validated_lesson(
    db: Session,
    *,
    slug: str = "licao-unit-offline",
    status: ValidationStatus = ValidationStatus.VALIDADO,
    offline_compatible: bool = True,
    is_premium: bool = False,
) -> Lesson:
    module = LearningModule(
        slug=f"mod-{slug}",
        title="Módulo Teste",
        description="Descrição técnica",
        display_order=1,
        source_reference="Fonte Técnica QA",
        usage_context="Uso em testes",
        validation_status=ValidationStatus.VALIDADO,
        is_demo_data=False,
    )
    db.add(module)
    db.flush()

    audio_ok = AudioAsset(
        title="Áudio validado",
        file_path="teste/valido.mp3",
        mime_type="audio/mpeg",
        duration_ms=1200,
        transcript_tupi="[termo-tupi-valido]",
        speaker_or_source="Acervo QA",
        source_reference="Fonte Áudio QA",
        usage_context="Uso em teste",
        validation_status=ValidationStatus.VALIDADO,
        validated_by="Curadoria QA",
        validated_at=utc_now(),
        is_demo_data=False,
    )
    audio_draft = AudioAsset(
        title="Áudio rascunho",
        file_path="teste/rascunho.mp3",
        mime_type="audio/mpeg",
        duration_ms=900,
        transcript_tupi="[termo-rascunho]",
        speaker_or_source="Acervo QA",
        source_reference="Fonte Áudio QA",
        usage_context="Uso em teste",
        validation_status=ValidationStatus.RASCUNHO,
        is_demo_data=False,
    )
    db.add_all([audio_ok, audio_draft])
    db.flush()

    lesson = Lesson(
        module_id=module.id,
        slug=slug,
        title="Lição Unitária Offline",
        summary="Resumo técnico",
        category="Introdução",
        level_order=1,
        is_premium=is_premium,
        offline_compatible=offline_compatible,
        source_reference="Fonte Lição QA",
        usage_context="Contexto de teste",
        validation_status=status,
        validated_by="Curadoria QA" if status == ValidationStatus.VALIDADO else None,
        validated_at=utc_now() if status == ValidationStatus.VALIDADO else None,
        is_demo_data=False,
    )
    db.add(lesson)
    db.flush()

    step1 = LessonStep(
        lesson_id=lesson.id,
        step_order=1,
        title="Etapa validada",
        content_body="Conteúdo validado.",
        tupi_term="[termo-valido]",
        portuguese_meaning="significado teste",
        audio_id=audio_ok.id,
        source_reference="Fonte Etapa 1",
        usage_context="Uso em teste",
        validation_status=ValidationStatus.VALIDADO,
        validated_by="Curadoria QA",
        validated_at=utc_now(),
        is_demo_data=False,
    )
    step_draft = LessonStep(
        lesson_id=lesson.id,
        step_order=2,
        title="Etapa rascunho oculta",
        content_body="Não pode vazar no pacote offline.",
        audio_id=audio_draft.id,
        source_reference="Fonte Etapa 2",
        usage_context="Uso em teste",
        validation_status=ValidationStatus.RASCUNHO,
        is_demo_data=False,
    )
    word_ok = VocabularyWord(
        lesson_id=lesson.id,
        word_tupi="[palavra-valida]",
        normalized_word="palavra-valida",
        translation_pt="palavra teste",
        audio_id=audio_draft.id,  # áudio não validado não deve ser enviado como reproduzível
        source_reference="Fonte Vocab",
        usage_context="Uso em teste",
        validation_status=ValidationStatus.VALIDADO,
        validated_by="Curadoria QA",
        validated_at=utc_now(),
        is_demo_data=False,
    )
    word_draft = VocabularyWord(
        lesson_id=lesson.id,
        word_tupi="[palavra-nao-validada]",
        normalized_word="palavra-nao-validada",
        translation_pt="rascunho",
        source_reference="Fonte Vocab",
        usage_context="Uso em teste",
        validation_status=ValidationStatus.PENDENTE_VALIDACAO,
        is_demo_data=False,
    )
    db.add_all([step1, step_draft, word_ok, word_draft])
    db.commit()
    return lesson


def test_gamification_idempotency_and_non_punitive_feedback(tmp_path) -> None:
    db = _make_session(tmp_path)
    try:
        user = _make_user(db)
        service = GamificationService(db)

        dash_initial = service.get_dashboard(user)
        assert dash_initial.profile.total_points == 0
        assert "penalidade" in dash_initial.feedback_message.lower()

        lesson_id = uuid.uuid4()
        first = service.award_points(
            user_id=user.id,
            source_type="lesson_completed",
            source_id=lesson_id,
            points=10,
            reason="Conclusão de lição teste",
            commit=True,
        )
        duplicate = service.award_points(
            user_id=user.id,
            source_type="lesson_completed",
            source_id=lesson_id,
            points=10,
            reason="Conclusão duplicada",
            commit=True,
        )
        assert first is not None
        assert duplicate is None

        service.update_goals(
            user,
            StudyGoalUpdateInput(daily_lesson_goal=2, daily_points_goal=10),
        )
        dash_reached = service.get_dashboard(user)
        assert dash_reached.profile.total_points == 10
        assert dash_reached.goal_reached_today is True
        assert dash_reached.goal_percent == 100
    finally:
        db.close()


def test_premium_requires_explicit_confirmation_and_tracks_status(tmp_path) -> None:
    db = _make_session(tmp_path)
    try:
        user = _make_user(db)
        service = PremiumService(db)
        overview = service.get_overview(user)
        assert len(overview.plans) == 2
        assert overview.has_active_premium is False
        assert any(p.is_demo_pricing for p in overview.plans)

        with pytest.raises(ValidationDomainError):
            service.activate_demo_premium(
                user,
                PremiumSubscribeInput(plan_code="premium_demo", confirm_conditions=False),
            )

        sub = service.activate_demo_premium(
            user,
            PremiumSubscribeInput(plan_code="premium_demo", confirm_conditions=True),
        )
        assert sub.confirmed_terms is True
        assert service.user_has_premium_access(user) is True

        service.cancel_subscription(user)
        assert service.user_has_premium_access(user) is False
    finally:
        db.close()


def test_offline_package_filters_unvalidated_content_and_excludes_pii(tmp_path) -> None:
    db = _make_session(tmp_path)
    try:
        user = _make_user(db, email="sigilo.pii@example.com")
        valid_lesson = _make_validated_lesson(db, slug="licao-valida-off")
        draft_lesson = _make_validated_lesson(
            db,
            slug="licao-rascunho-off",
            status=ValidationStatus.RASCUNHO,
        )
        incompat_lesson = _make_validated_lesson(
            db,
            slug="licao-incompativel-off",
            offline_compatible=False,
        )

        # Cria arquivo de áudio físico válido no diretório configurado
        audio_dir = tmp_path / "audio"
        (audio_dir / "teste").mkdir(parents=True, exist_ok=True)
        (audio_dir / "teste" / "valido.mp3").write_bytes(b"ID3test-audio")

        settings = Settings(
            app_env="test",
            secret_key="x" * 40,
            database_url="sqlite+pysqlite:///:memory:",
            audio_storage_dir=audio_dir,
        )
        service = OfflineService(db, settings=settings)

        pkg = service.build_lesson_package(valid_lesson.id, user=user)
        serialized = json.dumps(pkg, ensure_ascii=False)
        assert user.email not in serialized
        assert str(user.id) not in serialized
        assert len(pkg["steps"]) == 1
        assert pkg["steps"][0]["tupi_term"] == "[termo-valido]"
        assert pkg["steps"][0]["audio_available"] is True
        assert str(pkg["steps"][0]["audio_url"]).startswith("/audio/")
        assert str(pkg["steps"][0]["audio_url"]).endswith("/stream")
        assert len(pkg["vocabulary"]) == 1
        assert pkg["vocabulary"][0]["word_tupi"] == "[palavra-valida]"
        # Áudio vinculado em rascunho não pode vazar como reproduzível
        assert pkg["vocabulary"][0]["audio_available"] is False
        assert pkg["vocabulary"][0]["audio_url"] is None

        with pytest.raises(AuthorizationError):
            service.build_lesson_package(draft_lesson.id, user=user)
        with pytest.raises(AuthorizationError):
            service.build_lesson_package(incompat_lesson.id, user=user)
    finally:
        db.close()


def test_offline_sync_conflict_resolution_preserves_completion_and_detects_drift(tmp_path) -> None:
    db = _make_session(tmp_path)
    try:
        user = _make_user(db)
        lesson = _make_validated_lesson(db, slug="licao-sync-conflito")
        settings = Settings(
            app_env="test",
            secret_key="x" * 40,
            database_url="sqlite+pysqlite:///:memory:",
            audio_storage_dir=tmp_path / "audio",
        )
        service = OfflineService(db, settings=settings)
        progress_repo = ProgressRepository(db)

        pkg = service.build_lesson_package(lesson.id, user=user)
        version = str(pkg["content_version"])
        now = utc_now()

        # 1. Cliente sincroniza progresso inicial sem conflito
        res1 = service.sync_offline_progress(
            user,
            [
                OfflineSyncItem(
                    lesson_id=lesson.id,
                    content_version=version,
                    status="in_progress",
                    last_step_order=1,
                    client_updated_at=now,
                )
            ],
        )
        assert res1.conflict_count == 0
        assert res1.results[0].outcome == "applied"

        # 2. Cliente envia conclusão com content_version antiga (drift explícito sem perda)
        res2 = service.sync_offline_progress(
            user,
            [
                OfflineSyncItem(
                    lesson_id=lesson.id,
                    content_version="versao_antiga_000",
                    status="completed",
                    last_step_order=1,
                    client_updated_at=now + timedelta(minutes=2),
                )
            ],
        )
        assert res2.conflict_count == 1
        assert res2.results[0].outcome == "conflict_version_drift"
        saved_progress = progress_repo.get_lesson_progress(user_id=user.id, lesson_id=lesson.id)
        assert saved_progress is not None
        assert saved_progress.status == LessonProgressStatus.COMPLETED

        # 3. Outro dispositivo atrasado tenta enviar in_progress -> conclusão preservada
        res3 = service.sync_offline_progress(
            user,
            [
                OfflineSyncItem(
                    lesson_id=lesson.id,
                    content_version=version,
                    status="in_progress",
                    last_step_order=1,
                    client_updated_at=now - timedelta(minutes=10),
                )
            ],
        )
        assert res3.conflict_count == 1
        assert res3.results[0].outcome == "merged_with_server"
        after_merge = progress_repo.get_lesson_progress(user_id=user.id, lesson_id=lesson.id)
        assert after_merge is not None
        assert after_merge.status == LessonProgressStatus.COMPLETED
    finally:
        db.close()
