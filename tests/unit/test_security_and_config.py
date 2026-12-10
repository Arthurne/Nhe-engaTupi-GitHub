"""Testes unitários de configuração, hash Argon2id, CSRF e redação de logs."""

import logging

import pytest
from pydantic import ValidationError

from nheengatupi.core.config import Settings
from nheengatupi.core.logging import SensitiveDataFilter
from nheengatupi.core.security import (
    generate_csrf_token,
    generate_session_token,
    hash_password,
    hash_session_token,
    verify_csrf_token,
    verify_password,
)


def test_rejects_sqlite_outside_test_environment() -> None:
    """Garante que SQLite nunca possa ser configurado em produção ou desenvolvimento."""
    with pytest.raises(ValidationError, match="SQLite é proibido"):
        Settings(
            app_env="production",
            secret_key="prod-secret-key-with-sufficient-length-32chars",
            database_url="sqlite:///./prod.db",
        )


def test_rejects_default_secret_in_production() -> None:
    """Impede execução em produção com chave secreta padrão insegura."""
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        Settings(
            app_env="production",
            secret_key="dev-insecure-change-me-at-least-32-bytes-long",
            database_url="postgresql+psycopg://user:pass@localhost:5432/db",
        )


def test_argon2_password_hashing_and_verification() -> None:
    """Verifica armazenamento por hash Argon2id sem manter senha em texto puro."""
    raw = "SenhaForte@2026"
    hashed = hash_password(raw)

    assert hashed != raw
    assert hashed.startswith("$argon2")
    assert verify_password(raw, hashed) is True
    assert verify_password("SenhaErrada", hashed) is False


def test_session_token_hashing_is_deterministic_and_secret_bound() -> None:
    """Verifica que tokens de sessão são derivados com HMAC antes da persistência."""
    raw = generate_session_token()
    h1 = hash_session_token(raw, "secret-a-000000000000000000000000")
    h2 = hash_session_token(raw, "secret-a-000000000000000000000000")
    h3 = hash_session_token(raw, "secret-b-000000000000000000000000")

    assert raw != h1
    assert h1 == h2
    assert h1 != h3


def test_csrf_double_submit_validation() -> None:
    """Valida proteção CSRF vinculada ao escopo e rejeita tokens adulterados."""
    secret = "csrf-secret-key-at-least-32-chars-ok"
    token = generate_csrf_token(secret, binding_id="user-123")

    assert verify_csrf_token(token, token, secret, binding_id="user-123") is True
    assert verify_csrf_token(token, token, secret, binding_id="user-999") is False
    assert verify_csrf_token("tampered.token", token, secret, binding_id="user-123") is False
    assert verify_csrf_token(None, token, secret, binding_id="user-123") is False


def test_sensitive_data_filter_redacts_emails_and_secrets() -> None:
    """Assegura que logs não exponham e-mails, senhas ou tokens."""
    log_filter = SensitiveDataFilter()
    record = logging.LogRecord(
        name="nheengatupi.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Falha login email=estudante@exemplo.org password=minhasenha token=abc123",
        args=(),
        exc_info=None,
    )
    assert log_filter.filter(record) is True
    assert "estudante@exemplo.org" not in record.msg
    assert "minhasenha" not in record.msg
    assert "abc123" not in record.msg
    assert "[EMAIL_REDACTED]" in record.msg
    assert "password=[REDACTED]" in record.msg
    assert "token=[REDACTED]" in record.msg
