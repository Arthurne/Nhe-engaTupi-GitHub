"""Testes unitários das regras de negócio de aprendizagem e quizzes (US01, US02)."""

import uuid

import pytest

from nheengatupi.core.config import Settings
from nheengatupi.core.exceptions import ValidationDomainError
from nheengatupi.modules.quizzes.service import QuizService


def test_quiz_state_token_rejects_tampering(monkeypatch: pytest.MonkeyPatch) -> None:
    """Garante que o estado assinado do quiz rejeite adulteração."""
    settings = Settings(
        app_env="test",
        secret_key="unit-test-secret-key-with-at-least-32-bytes",
        database_url="sqlite+pysqlite:///:memory:",
    )
    service = QuizService(db=None, settings=settings)  # type: ignore[arg-type]
    lesson_id = uuid.uuid4()
    q_id = uuid.uuid4()

    token = service._encode_state(lesson_id, {str(q_id): True})
    decoded = service._decode_state(token, lesson_id)
    assert decoded == {str(q_id): True}

    tampered = "invalid" + token[7:]
    with pytest.raises(ValidationDomainError, match="inválido"):
        service._decode_state(tampered, lesson_id)
