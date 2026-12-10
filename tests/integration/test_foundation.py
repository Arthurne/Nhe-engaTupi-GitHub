"""Testes da fundação técnica: configuração, banco, inicialização, health check e entidades."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError

from nheengatupi.core.database import get_db, get_session_factory
from nheengatupi.core.security import hash_password
from nheengatupi.main import create_app
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.curation.models import (
    ContentSource,
    ContentValidation,
    ReportTargetType,
)
from nheengatupi.modules.learning.models import LearningModule, Lesson, VocabularyWord
from nheengatupi.shared.enums import UserRole, ValidationStatus


def test_env_example_contains_required_configuration_keys() -> None:
    """Garante presença de .env.example com variáveis essenciais sem credenciais reais."""
    env_example = Path(".env.example").read_text(encoding="utf-8")
    for required_key in ("APP_NAME=", "APP_ENV=", "SECRET_KEY=", "DATABASE_URL="):
        assert required_key in env_example


def test_database_session_dependency_executes_select_one(client: TestClient) -> None:
    """Verifica que get_db fornece sessão funcional conectada ao banco."""
    db_gen = get_db()
    session = next(db_gen)
    try:
        result = session.execute(text("SELECT 1")).scalar_one()
        assert result == 1
    finally:
        db_gen.close()


def test_app_initialization_mounts_static_and_registers_routes(client: TestClient) -> None:
    """Confirma inicialização da aplicação FastAPI, rotas principais e ativos estáticos."""
    app = create_app()
    paths = {getattr(route, "path", None) for route in app.routes}
    assert "/health" in paths
    assert "/" in paths

    css_resp = client.get("/static/css/main.css")
    assert css_resp.status_code == 200
    assert ":root" in css_resp.text


def test_health_check_returns_503_when_database_fails(client: TestClient) -> None:
    """Confirma retorno 503 seguro em /health quando o banco está indisponível."""

    class _BrokenSession:
        def execute(self, *_args, **_kwargs):
            raise OperationalError("SELECT 1", {}, Exception("db down"))

    def _override_broken_db():
        yield _BrokenSession()

    client.app.dependency_overrides[get_db] = _override_broken_db  # type: ignore[attr-defined]
    try:
        resp = client.get("/health")
        assert resp.status_code == 503
        assert resp.json() == {"status": "degraded", "database": "unavailable"}
    finally:
        client.app.dependency_overrides.pop(get_db, None)  # type: ignore[attr-defined]


def test_foundation_entities_relationships_and_constraints(client: TestClient) -> None:
    """Valida chaves, relacionamentos e restrições das 6 entidades fundamentais."""
    session_factory = get_session_factory()
    with session_factory() as db:
        curator = User(
            email="curador.fundacao@exemplo.org",
            display_name="Curador QA",
            password_hash=hash_password("SenhaSegura123"),
            role=UserRole.CURATOR,
            is_active=True,
        )
        source = ContentSource(
            code="SRC-TEST-001",
            title="Fonte Técnica de Teste",
            author_or_institution="Equipe QA",
            publication_year=2025,
            source_type="teste_tecnico",
            is_verified_source=True,
        )
        db.add_all([curator, source])
        db.flush()

        module = LearningModule(
            slug="modulo-teste-01",
            title="Módulo Estrutural 1",
            description="Agrupamento técnico de lições.",
            display_order=1,
            source_id=source.id,
            source_reference=source.title,
            usage_context="Contexto técnico de teste",
            validation_status=ValidationStatus.RASCUNHO,
            is_demo_data=True,
        )
        db.add(module)
        db.flush()

        lesson = Lesson(
            module_id=module.id,
            source_id=source.id,
            slug="licao-fundacao-01",
            title="Lição Estrutural 1",
            summary="Resumo técnico de teste.",
            level_order=1,
            source_reference=source.title,
            usage_context="Contexto técnico de teste",
            validation_status=ValidationStatus.RASCUNHO,
            is_demo_data=True,
        )
        db.add(lesson)
        db.flush()

        word = VocabularyWord(
            lesson_id=lesson.id,
            source_id=source.id,
            word_tupi="[termo-tecnico-01]",
            normalized_word="termo-tecnico-01",
            translation_pt="Tradução técnica de teste",
            source_reference=source.title,
            usage_context="Contexto técnico de teste",
            validation_status=ValidationStatus.RASCUNHO,
            is_demo_data=True,
        )
        validation = ContentValidation(
            content_type=ReportTargetType.LESSON,
            content_id=lesson.id,
            source_id=source.id,
            status=ValidationStatus.RASCUNHO,
            validator_user_id=curator.id,
            validator_name=curator.display_name,
            validation_notes="Registro inicial técnico.",
            is_demo_data=True,
        )
        db.add_all([word, validation])
        db.commit()

        db.refresh(module)
        assert len(module.lessons) == 1
        assert module.lessons[0].vocabulary_words[0].word_tupi == "[termo-tecnico-01]"

        # Restrição de unicidade em ContentValidation (content_type, content_id)
        duplicate_validation = ContentValidation(
            content_type=ReportTargetType.LESSON,
            content_id=lesson.id,
            status=ValidationStatus.PENDENTE_VALIDACAO,
            is_demo_data=True,
        )
        db.add(duplicate_validation)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
