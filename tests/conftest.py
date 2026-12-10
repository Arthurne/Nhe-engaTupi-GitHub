"""Fixtures de testes isolados com compatibilidade PostgreSQL e suporte a TEST_DATABASE_URL."""

import os
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from nheengatupi.core.config import get_settings
from nheengatupi.core.database import Base, get_engine, get_session_factory
from nheengatupi.main import create_app


def _clear_caches() -> None:
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()


@pytest.fixture()
def test_db_url(tmp_path: Path) -> str:
    """Usa TEST_DATABASE_URL (PostgreSQL) quando configurada; senão usa SQLite isolado em teste.

    Justificativa: permite executar a suíte automatizada em ambientes sem servidor PostgreSQL local,
    mantendo modelos e migrações compatíveis com PostgreSQL (proibido SQLite fora de APP_ENV=test).
    """
    configured = os.environ.get("TEST_DATABASE_URL")
    if configured:
        return configured
    return f"sqlite+pysqlite:///{(tmp_path / 'test_isolated.sqlite3').as_posix()}"


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch, test_db_url: str) -> Generator[TestClient, None, None]:
    """Cria TestClient FastAPI com banco isolado e tabelas criadas por teste."""
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("SECRET_KEY", "test-secret-key-with-at-least-32-characters-0001")
    monkeypatch.setenv("DATABASE_URL", test_db_url)
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "false")
    _clear_caches()

    engine = get_engine()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    app = create_app()
    with TestClient(app) as test_client:
        yield test_client

    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    _clear_caches()
