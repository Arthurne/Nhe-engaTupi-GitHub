"""Utilitários criptográficos: hash Argon2id, tokens de sessão e proteção CSRF."""

import hashlib
import hmac
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

_password_hasher = PasswordHasher()


def hash_password(plain_password: str) -> str:
    """Gera hash Argon2id seguro para armazenamento de senhas."""
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verifica senha em texto contra hash Argon2id armazenado."""
    try:
        return _password_hasher.verify(password_hash, plain_password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def generate_session_token() -> str:
    """Gera token aleatório de alta entropia para cookie de sessão."""
    return secrets.token_urlsafe(32)


def hash_session_token(raw_token: str, secret_key: str) -> str:
    """Deriva resumo HMAC-SHA256 do token de sessão para persistência segura."""
    return hmac.new(
        secret_key.encode("utf-8"),
        raw_token.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def generate_csrf_token(secret_key: str, binding_id: str | None = None) -> str:
    """Gera token CSRF assinado com nonce aleatório e vínculo opcional de sessão."""
    nonce = secrets.token_urlsafe(24)
    scope = binding_id or "anon"
    payload = f"{scope}:{nonce}"
    signature = hmac.new(
        secret_key.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"{nonce}.{signature}"


def verify_csrf_token(
    submitted_token: str | None,
    cookie_token: str | None,
    secret_key: str,
    binding_id: str | None = None,
) -> bool:
    """Valida token CSRF pelo padrão double-submit assinado com HMAC."""
    if not submitted_token or not cookie_token:
        return False
    if not hmac.compare_digest(submitted_token, cookie_token):
        return False
    parts = submitted_token.split(".", 1)
    if len(parts) != 2:
        return False
    nonce, signature = parts
    scope = binding_id or "anon"
    expected_sig = hmac.new(
        secret_key.encode("utf-8"),
        f"{scope}:{nonce}".encode(),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(signature, expected_sig)
