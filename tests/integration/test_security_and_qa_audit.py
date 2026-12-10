"""Testes de regressão e segurança da auditoria QA (Etapa 8)."""

import logging
import re
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.database import get_session_factory
from nheengatupi.core.logging import SensitiveDataFilter
from nheengatupi.core.security import hash_password
from nheengatupi.modules.audio.models import AudioAsset
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.dictionary.models import DictionaryEntry
from nheengatupi.modules.dictionary.normalization import normalize_search_text
from nheengatupi.modules.learning.models import LearningModule, Lesson, LessonStep
from nheengatupi.modules.progress.models import UserActivityEvent, UserLessonProgress
from nheengatupi.modules.quizzes.models import QuizOption, QuizQuestion
from nheengatupi.shared.enums import UserRole, ValidationStatus
from nheengatupi.shared.mixins import utc_now


def _extract_csrf(html: str) -> str:
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    if match is None:
        match = re.search(r'id="offline-csrf-token"\s+value="([^"]+)"', html)
    assert match is not None
    return match.group(1)


def _extract_input_value(html: str, name: str) -> str:
    match = re.search(rf'name="{name}"\s+value="([^"]*)"', html)
    assert match is not None
    return match.group(1)


def _create_user_and_login(
    client: TestClient,
    *,
    email: str,
    password: str,
    role: UserRole = UserRole.STUDENT,
) -> tuple[uuid.UUID, str]:
    session_factory = get_session_factory()
    with session_factory() as db:
        user = User(
            email=email,
            display_name="Pessoa Auditoria QA",
            password_hash=hash_password(password),
            role=role,
            is_active=True,
        )
        db.add(user)
        db.commit()
        user_id = user.id

    page = client.get("/auth/login")
    resp = client.post(
        "/auth/login",
        data={
            "email": email,
            "password": password,
            "csrf_token": _extract_csrf(page.text),
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    return user_id, _extract_csrf(resp.text)


def _seed_qa_dataset(audio_dir: Path) -> dict[str, str]:
    (audio_dir / "qa").mkdir(parents=True, exist_ok=True)
    (audio_dir / "qa" / "premium.mp3").write_bytes(b"ID3premium-audio")
    (audio_dir / "qa" / "gratuito.mp3").write_bytes(b"ID3free-audio")

    session_factory = get_session_factory()
    with session_factory() as db:
        mod = LearningModule(
            slug="mod-qa-audit",
            title="Módulo QA",
            description="Módulo técnico",
            display_order=1,
            source_reference="Fonte QA",
            usage_context="Auditoria",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Curadoria QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        db.add(mod)
        db.flush()

        free_audio = AudioAsset(
            title="Áudio gratuito QA",
            file_path="qa/gratuito.mp3",
            mime_type="audio/mpeg",
            duration_ms=500,
            transcript_tupi="[termo-gratis]",
            speaker_or_source="Acervo QA",
            source_reference="Fonte QA",
            usage_context="Auditoria",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Curadoria QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        prem_audio = AudioAsset(
            title="Áudio premium QA",
            file_path="qa/premium.mp3",
            mime_type="audio/mpeg",
            duration_ms=500,
            transcript_tupi="[termo-premium]",
            speaker_or_source="Acervo QA",
            source_reference="Fonte QA",
            usage_context="Auditoria",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Curadoria QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        db.add_all([free_audio, prem_audio])
        db.flush()

        free_lesson = Lesson(
            module_id=mod.id,
            slug="qa-licao-free",
            title="Lição Free QA",
            summary="Lição gratuita",
            category="Introdução",
            level_order=1,
            is_premium=False,
            offline_compatible=True,
            source_reference="Fonte QA",
            usage_context="Auditoria",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Curadoria QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        other_lesson = Lesson(
            module_id=mod.id,
            slug="qa-licao-outra",
            title="Outra Lição QA",
            summary="Segunda lição",
            category="Introdução",
            level_order=2,
            is_premium=False,
            offline_compatible=True,
            source_reference="Fonte QA",
            usage_context="Auditoria",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Curadoria QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        prem_lesson = Lesson(
            module_id=mod.id,
            slug="qa-licao-premium",
            title="Lição Premium QA",
            summary="Lição paga",
            category="Avançado",
            level_order=3,
            is_premium=True,
            offline_compatible=True,
            source_reference="Fonte QA",
            usage_context="Auditoria",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Curadoria QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        draft_lesson = Lesson(
            module_id=mod.id,
            slug="qa-licao-rascunho",
            title="Lição Rascunho QA",
            summary="Rascunho",
            category="Rascunho",
            level_order=4,
            is_premium=False,
            offline_compatible=False,
            source_reference="Fonte QA",
            usage_context="Auditoria",
            validation_status=ValidationStatus.RASCUNHO,
            is_demo_data=False,
        )
        db.add_all([free_lesson, other_lesson, prem_lesson, draft_lesson])
        db.flush()

        db.add_all(
            [
                LessonStep(
                    lesson_id=free_lesson.id,
                    step_order=1,
                    title="Etapa 1",
                    content_body="Passo 1",
                    audio_id=free_audio.id,
                    source_reference="Fonte QA",
                    usage_context="Auditoria",
                    validation_status=ValidationStatus.VALIDADO,
                    validated_by="Curadoria QA",
                    validated_at=utc_now(),
                    is_demo_data=False,
                ),
                LessonStep(
                    lesson_id=free_lesson.id,
                    step_order=2,
                    title="Etapa 2",
                    content_body="Passo 2",
                    source_reference="Fonte QA",
                    usage_context="Auditoria",
                    validation_status=ValidationStatus.VALIDADO,
                    validated_by="Curadoria QA",
                    validated_at=utc_now(),
                    is_demo_data=False,
                ),
                LessonStep(
                    lesson_id=other_lesson.id,
                    step_order=1,
                    title="Etapa única",
                    content_body="Passo único",
                    source_reference="Fonte QA",
                    usage_context="Auditoria",
                    validation_status=ValidationStatus.VALIDADO,
                    validated_by="Curadoria QA",
                    validated_at=utc_now(),
                    is_demo_data=False,
                ),
                LessonStep(
                    lesson_id=prem_lesson.id,
                    step_order=1,
                    title="Etapa Premium",
                    content_body="Passo Premium",
                    audio_id=prem_audio.id,
                    source_reference="Fonte QA",
                    usage_context="Auditoria",
                    validation_status=ValidationStatus.VALIDADO,
                    validated_by="Curadoria QA",
                    validated_at=utc_now(),
                    is_demo_data=False,
                ),
            ]
        )

        q1 = QuizQuestion(
            lesson_id=free_lesson.id,
            question_order=1,
            prompt="Pergunta Free QA?",
            explanation_text="Explicação Free QA.",
            source_reference="Fonte QA",
            usage_context="Auditoria",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Curadoria QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        q2 = QuizQuestion(
            lesson_id=other_lesson.id,
            question_order=1,
            prompt="Pergunta Outra QA?",
            explanation_text="Explicação Outra QA.",
            source_reference="Fonte QA",
            usage_context="Auditoria",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Curadoria QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        q_prem = QuizQuestion(
            lesson_id=prem_lesson.id,
            question_order=1,
            prompt="Pergunta Premium QA?",
            explanation_text="Explicação Premium QA.",
            source_reference="Fonte QA",
            usage_context="Auditoria",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Curadoria QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        db.add_all([q1, q2, q_prem])
        db.flush()

        o1_ok = QuizOption(
            question_id=q1.id,
            option_order=1,
            option_text="Correta",
            is_correct=True,
        )
        o2_ok = QuizOption(
            question_id=q2.id,
            option_order=1,
            option_text="Outra Correta",
            is_correct=True,
        )
        o3_ok = QuizOption(
            question_id=q_prem.id,
            option_order=1,
            option_text="Premium Correta",
            is_correct=True,
        )
        db.add_all([o1_ok, o2_ok, o3_ok])

        for i in range(1, 14):
            term = f"[Verbete-Paginado-{i:02d}]"
            db.add(
                DictionaryEntry(
                    term_tupi=term,
                    normalized_term=normalize_search_text(term),
                    meaning_pt=f"Significado {i:02d}",
                    normalized_meaning=normalize_search_text(f"Significado {i:02d}"),
                    source_reference="Fonte Lexical QA",
                    usage_context="Paginação",
                    validation_status=ValidationStatus.VALIDADO,
                    validated_by="Curadoria QA",
                    validated_at=utc_now(),
                    is_demo_data=False,
                )
            )
        db.commit()

        return {
            "free_lesson_id": str(free_lesson.id),
            "free_slug": free_lesson.slug,
            "other_slug": other_lesson.slug,
            "prem_slug": prem_lesson.slug,
            "draft_slug": draft_lesson.slug,
            "free_audio_id": str(free_audio.id),
            "prem_audio_id": str(prem_audio.id),
            "q1_id": str(q1.id),
            "o1_id": str(o1_ok.id),
            "q2_id": str(q2.id),
            "o2_id": str(o2_ok.id),
        }


def test_qa_quiz_attempt_idor_and_completed_immutability(client: TestClient) -> None:
    """Impede reutilização de attempt_id em outra lição ou após conclusão do quiz."""
    ids = _seed_qa_dataset(get_settings().audio_storage_dir)
    _, csrf = _create_user_and_login(client, email="qa.quiz@example.com", password="SenhaForte!123")

    quiz_page = client.get(f"/lessons/{ids['free_slug']}/quiz")
    assert quiz_page.status_code == 200
    state_1 = _extract_input_value(quiz_page.text, "quiz_state")
    attempt_1 = _extract_input_value(quiz_page.text, "attempt_id")

    # Tentar usar attempt_id da lição 1 na lição 2 deve falhar com 422
    cross_lesson = client.post(
        f"/lessons/{ids['other_slug']}/quiz/answer",
        data={
            "question_id": ids["q2_id"],
            "option_id": ids["o2_id"],
            "quiz_state": "",
            "attempt_id": attempt_1,
            "csrf_token": csrf,
        },
    )
    assert cross_lesson.status_code == 422

    # Responder e concluir tentativa 1 normalmente
    ans_ok = client.post(
        f"/lessons/{ids['free_slug']}/quiz/answer",
        data={
            "question_id": ids["q1_id"],
            "option_id": ids["o1_id"],
            "quiz_state": state_1,
            "attempt_id": attempt_1,
            "csrf_token": csrf,
        },
    )
    assert ans_ok.status_code == 200
    comp = client.post(
        f"/lessons/{ids['free_slug']}/quiz/complete",
        data={
            "quiz_state": _extract_input_value(ans_ok.text, "quiz_state"),
            "attempt_id": attempt_1,
            "csrf_token": csrf,
        },
    )
    assert comp.status_code == 200

    # Tentar alterar ou re-finalizar a mesma tentativa concluída deve retornar 409 Conflict
    tamper_ans = client.post(
        f"/lessons/{ids['free_slug']}/quiz/answer",
        data={
            "question_id": ids["q1_id"],
            "option_id": ids["o1_id"],
            "quiz_state": "",
            "attempt_id": attempt_1,
            "csrf_token": csrf,
        },
    )
    assert tamper_ans.status_code == 409

    tamper_comp = client.post(
        f"/lessons/{ids['free_slug']}/quiz/complete",
        data={"quiz_state": "", "attempt_id": attempt_1, "csrf_token": csrf},
    )
    assert tamper_comp.status_code == 409


def test_qa_premium_audio_stream_enforces_subscription_and_ui_gating(client: TestClient) -> None:
    """Áudio exclusivo de lição Premium exige assinatura e catálogo mostra CTA adequado."""
    ids = _seed_qa_dataset(get_settings().audio_storage_dir)

    # Visitante: áudio gratuito funciona (200), áudio exclusivo Premium bloqueado (403)
    assert client.get(f"/audio/{ids['free_audio_id']}/stream").status_code == 200
    assert client.get(f"/audio/{ids['prem_audio_id']}/stream").status_code == 403

    # Páginas de listagem mostram CTA para /premium sem induzir erro 403
    lessons_html = client.get("/lessons").text
    assert "Acessar com Premium" in lessons_html
    quizzes_html = client.get("/quizzes").text
    assert "Acessar com Premium" in quizzes_html

    # Usuário autenticado sem Premium continua recebendo 403 no stream Premium
    _, csrf = _create_user_and_login(
        client,
        email="qa.audioprem@example.com",
        password="SenhaForte!123",
    )
    assert client.get(f"/audio/{ids['prem_audio_id']}/stream").status_code == 403

    # Após ativar Premium demonstrativo, o stream é liberado (200)
    client.post(
        "/premium/subscribe",
        data={"plan_code": "premium_demo", "confirm_conditions": "true", "csrf_token": csrf},
        follow_redirects=True,
    )
    assert client.get(f"/audio/{ids['prem_audio_id']}/stream").status_code == 200


def test_qa_curator_can_add_draft_quiz_on_premium_and_draft_lessons(client: TestClient) -> None:
    """Curador consegue cadastrar questão em rascunho até para lições Premium ou em rascunho."""
    ids = _seed_qa_dataset(get_settings().audio_storage_dir)
    _, csrf = _create_user_and_login(
        client,
        email="qa.curador@example.com",
        password="SenhaForte!123",
        role=UserRole.CURATOR,
    )

    for target_slug in (ids["prem_slug"], ids["draft_slug"]):
        resp = client.post(
            f"/lessons/{target_slug}/quiz/manage/new",
            data={
                "prompt": f"Questão de curadoria para {target_slug}",
                "explanation_text": "Explicação pedagógica válida.",
                "correct_option": "Resposta correta",
                "distractor_1": "Distrator 1",
                "source_reference": "Fonte Curadoria",
                "usage_context": "Contexto QA",
                "csrf_token": csrf,
            },
            follow_redirects=False,
        )
        assert resp.status_code == 303


def test_qa_progress_step_monotonic_unique_completion_and_archived_filter(
    client: TestClient,
) -> None:
    """Evita regressão de etapa, eventos duplicados de conclusão e links quebrados no histórico."""
    ids = _seed_qa_dataset(get_settings().audio_storage_dir)
    user_id, csrf = _create_user_and_login(
        client,
        email="qa.progresso@example.com",
        password="SenhaForte!123",
    )

    # Avança para etapa 2 e volta para etapa 1: last_step_order deve permanecer 2
    assert client.get(f"/lessons/{ids['free_slug']}?step=2").status_code == 200
    assert client.get(f"/lessons/{ids['free_slug']}?step=1").status_code == 200

    session_factory = get_session_factory()
    with session_factory() as db:
        prog = (
            db.query(UserLessonProgress)
            .filter_by(user_id=user_id, lesson_id=uuid.UUID(ids["free_lesson_id"]))
            .one()
        )
        assert prog.last_step_order == 2

    # Conclui duas vezes seguidas: evento lesson_completed deve ser registrado apenas uma vez
    client.post(f"/lessons/{ids['free_slug']}/complete", data={"csrf_token": csrf})
    client.post(f"/lessons/{ids['free_slug']}/complete", data={"csrf_token": csrf})

    with session_factory() as db:
        events = (
            db.query(UserActivityEvent)
            .filter_by(user_id=user_id, event_type="lesson_completed")
            .all()
        )
        assert len(events) == 1

    # /goals deve contabilizar a lição concluída hoje na meta diária de lições
    goals_resp = client.get("/goals")
    assert "1 / 1 lição(ões)/dia" in goals_resp.text

    # Enviar texto não numérico em POST /goals deve exibir 422 HTML amigável (sem 500/JSON cru)
    invalid_goals = client.post(
        "/goals",
        data={"daily_lesson_goal": "abc", "daily_points_goal": "20", "csrf_token": csrf},
    )
    assert invalid_goals.status_code == 422
    assert "no seu próprio ritmo" in invalid_goals.text

    # Arquivar lição não pode deixar link quebrado em /progress ou /review
    with session_factory() as db:
        from nheengatupi.modules.learning.models import Lesson

        les = db.query(Lesson).filter_by(id=uuid.UUID(ids["free_lesson_id"])).one()
        les.validation_status = ValidationStatus.ARQUIVADO
        db.commit()

    assert f"/lessons/{ids['free_slug']}" not in client.get("/progress").text
    assert f"/lessons/{ids['free_slug']}" not in client.get("/review").text


def test_qa_dictionary_wildcard_escape_and_pagination_clamp(client: TestClient) -> None:
    """Escapa curingas SQL LIKE e evita página vazia quando page > total_pages."""
    _seed_qa_dataset(get_settings().audio_storage_dir)

    wildcard = client.get("/dictionary?q=%25_")
    assert wildcard.status_code == 200
    assert "Verbete-Paginado-01" not in wildcard.text

    clamped = client.get("/dictionary?page=99")
    assert clamped.status_code == 200
    assert "página 2 de 2" in clamped.text
    assert "Verbete-Paginado-" in clamped.text


def test_qa_security_headers_sw_json_validation_and_deleted_session(client: TestClient) -> None:
    """Verifica headers CSP, SW sem cache autenticado/404, erros JSON e sessão pós-exclusão."""
    home = client.get("/")
    csp = home.headers.get("Content-Security-Policy", "")
    assert "base-uri 'self'" in csp
    assert "object-src 'none'" in csp
    assert "Permissions-Policy" in home.headers
    assert 'name="htmx-config"' in home.text

    sw_text = client.get("/sw.js").text
    assert "audio-player.js" not in sw_text
    assert 'url.pathname === "/offline"' not in sw_text

    # Endpoints JSON offline tratam JSON malformado (400) e schema inválido (422) sem HTTP 500
    user_id, csrf = _create_user_and_login(
        client,
        email="qa.offlinejson@example.com",
        password="SenhaForte!123",
    )
    bad_json = client.post(
        "/offline/sync",
        content=b"{json-quebrado",
        headers={"Content-Type": "application/json", "X-CSRF-Token": csrf},
    )
    assert bad_json.status_code == 400

    bad_schema = client.post(
        "/offline/logs",
        json={"csrf_token": csrf, "lesson_id": "nao-eh-uuid", "content_version": "1"},
    )
    assert bad_schema.status_code == 422

    # Usuário com deleted_at preenchido perde imediatamente validade da sessão
    session_factory = get_session_factory()
    with session_factory() as db:
        u = db.query(User).filter_by(id=user_id).one()
        u.deleted_at = utc_now()
        db.commit()

    assert client.get("/goals", follow_redirects=False).status_code in (302, 303, 401)


def test_qa_config_production_guardrails_and_log_filter() -> None:
    """Rejeita DEBUG=True e segredo fraco em produção e mascara tokens Bearer e JSON."""
    with pytest.raises(ValidationError, match="DEBUG"):
        Settings(
            app_env="production",
            debug=True,
            secret_key="prod-secret-key-with-sufficient-length-32chars",
            database_url="postgresql+psycopg://user:pass@localhost:5432/db",
        )

    with pytest.raises(ValidationError, match="SECRET_KEY"):
        Settings(
            app_env="production",
            secret_key="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
            database_url="postgresql+psycopg://user:pass@localhost:5432/db",
        )

    log_filter = SensitiveDataFilter()
    record = logging.LogRecord(
        name="nheengatupi.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg='Authorization: Bearer eyJhbGciOiJIUzI1NiJ9 payload={"password": "segredo"}',
        args=(),
        exc_info=None,
    )
    assert log_filter.filter(record) is True
    assert "eyJhbGciOiJIUzI1NiJ9" not in record.msg
    assert "segredo" not in record.msg
    assert "[REDACTED]" in record.msg
