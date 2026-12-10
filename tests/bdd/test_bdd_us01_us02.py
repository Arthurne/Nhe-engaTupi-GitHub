"""Testes BDD e de integração para US01 (Lições básicas) e US02 (Quizzes)."""

import re

from fastapi.testclient import TestClient

from nheengatupi.core.database import get_session_factory
from nheengatupi.modules.curation.workflow import build_demo_provenance
from nheengatupi.modules.learning.models import Lesson, LessonStep
from nheengatupi.modules.quizzes.models import QuizAttempt, QuizOption, QuizQuestion
from nheengatupi.shared.enums import ValidationStatus
from nheengatupi.shared.mixins import utc_now


def _extract_csrf(html: str) -> str:
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match is not None
    return match.group(1)


def _seed_validated_lesson_and_quiz(*, include_unvalidated: bool = True) -> dict[str, str]:
    """Cria registros estruturais de teste (marcados como registro de teste técnico)."""
    session_factory = get_session_factory()
    with session_factory() as db:
        lesson = Lesson(
            slug="licao-teste-basica",
            title="Lição Introdutória (Registro de Teste)",
            summary="Estrutura de lição básica para verificação funcional do fluxo US01.",
            category="Introdução",
            level_order=1,
            is_premium=False,
            offline_compatible=True,
            source_reference="Fonte de Teste Automatizado (Registro Sintético)",
            usage_context="Validação funcional de leitura progressiva sem dados inventados.",
            linguistic_variant="Variante de teste",
            uncertainty_note="Registro sintético usado apenas para validar fluxo de software.",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Equipe QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        db.add(lesson)
        db.flush()

        step1 = LessonStep(
            lesson_id=lesson.id,
            step_order=1,
            title="Etapa 1: Conceito inicial",
            content_body="Conteúdo explicativo da primeira etapa.",
            tupi_term="[Termo-Exemplo-1]",
            portuguese_meaning="Significado ilustrativo 1",
            source_reference="Fonte de Teste Automatizado",
            usage_context="Contexto da etapa 1.",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Equipe QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        step2 = LessonStep(
            lesson_id=lesson.id,
            step_order=2,
            title="Etapa 2: Aprofundamento",
            content_body="Conteúdo explicativo da segunda etapa.",
            tupi_term="[Termo-Exemplo-2]",
            portuguese_meaning="Significado ilustrativo 2",
            source_reference="Fonte de Teste Automatizado",
            usage_context="Contexto da etapa 2.",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Equipe QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        db.add_all([step1, step2])

        q1 = QuizQuestion(
            lesson_id=lesson.id,
            question_order=1,
            prompt="Qual opção corresponde ao Termo-Exemplo-1?",
            explanation_text="Explicação educativa: o Termo-Exemplo-1 liga-se ao significado 1.",
            source_reference="Fonte de Teste Automatizado",
            usage_context="Prática da lição introdutória.",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Equipe QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        db.add(q1)
        db.flush()

        opt_correct = QuizOption(
            question_id=q1.id,
            option_order=1,
            option_text="Significado ilustrativo 1",
            is_correct=True,
        )
        opt_wrong = QuizOption(
            question_id=q1.id,
            option_order=2,
            option_text="Outro significado incorreto",
            is_correct=False,
        )
        db.add_all([opt_correct, opt_wrong])

        if include_unvalidated:
            draft_lesson = Lesson(
                slug="licao-rascunho-oculta",
                title="Lição Rascunho Não Validada",
                summary="Nunca deve aparecer na lista pública.",
                level_order=2,
                source_reference="Sem revisão",
                usage_context="Rascunho interno",
                validation_status=ValidationStatus.RASCUNHO,
                is_demo_data=False,
            )
            demo_meta = build_demo_provenance("Demo oculta por padrão")
            demo_lesson = Lesson(
                slug="licao-demo-marcada",
                title="Lição Demonstrativa",
                summary="Visível apenas quando ENABLE_DEMO_CONTENT=true.",
                level_order=3,
                **demo_meta,
            )
            db.add_all([draft_lesson, demo_lesson])

        db.commit()
        return {
            "lesson_slug": lesson.slug,
            "question_id": str(q1.id),
            "correct_option_id": str(opt_correct.id),
            "wrong_option_id": str(opt_wrong.id),
        }


def test_bdd_us01_no_published_lessons_shows_clear_empty_state(client: TestClient) -> None:
    """BDD US01 (alternativo): quando não há lições publicadas, informa sem erro técnico."""
    resp = client.get("/lessons")
    assert resp.status_code == 200
    assert "Nenhuma lição disponível no momento" in resp.text


def test_bdd_us01_open_published_lesson_and_navigate_steps_without_login(
    client: TestClient,
) -> None:
    """BDD US01 (principal) + UE15: listar lições válidas, ocultar rascunho e navegar etapas."""
    seeded = _seed_validated_lesson_and_quiz(include_unvalidated=True)

    list_resp = client.get("/lessons")
    assert list_resp.status_code == 200
    assert "Lição Introdutória (Registro de Teste)" in list_resp.text
    assert "Lição Rascunho Não Validada" not in list_resp.text
    assert "Lição Demonstrativa" not in list_resp.text

    step1_resp = client.get(f"/lessons/{seeded['lesson_slug']}")
    assert step1_resp.status_code == 200
    assert "Etapa 1" in step1_resp.text
    assert "[Termo-Exemplo-1]" in step1_resp.text
    assert "Fonte de Teste Automatizado" in step1_resp.text
    assert "Próxima etapa" in step1_resp.text

    step2_resp = client.get(f"/lessons/{seeded['lesson_slug']}?step=2")
    assert step2_resp.status_code == 200
    assert "Etapa 2" in step2_resp.text
    assert "Praticar com Quiz" in step2_resp.text

    # Rascunho direto via URL retorna 404
    assert client.get("/lessons/licao-rascunho-oculta").status_code == 404


def test_bdd_us02_quiz_respectful_feedback_retry_and_final_result(client: TestClient) -> None:
    """BDD US02: feedback respeitoso ao errar, explicação, retry e acerto."""
    seeded = _seed_validated_lesson_and_quiz(include_unvalidated=False)
    slug = seeded["lesson_slug"]

    quiz_page = client.get(f"/lessons/{slug}/quiz")
    assert quiz_page.status_code == 200
    assert "Qual opção corresponde ao Termo-Exemplo-1?" in quiz_page.text
    csrf = _extract_csrf(quiz_page.text)
    state_match = re.search(r'name="quiz_state"\s+value="([^"]+)"', quiz_page.text)
    assert state_match is not None
    state_token = state_match.group(1)

    # 1. Resposta incorreta: feedback respeitoso, explicação e nova tentativa (UE04/UE20)
    wrong_resp = client.post(
        f"/lessons/{slug}/quiz/answer",
        data={
            "question_id": seeded["question_id"],
            "option_id": seeded["wrong_option_id"],
            "quiz_state": state_token,
            "csrf_token": csrf,
        },
        headers={"HX-Request": "true"},
    )
    assert wrong_resp.status_code == 200
    assert "Errar faz parte do aprendizado" in wrong_resp.text
    assert "Explicação educativa" in wrong_resp.text
    assert "Tentar novamente" in wrong_resp.text

    # 2. Nova tentativa com resposta correta
    new_state_match = re.search(r'name="quiz_state"\s+value="([^"]+)"', wrong_resp.text)
    assert new_state_match is not None
    updated_state = new_state_match.group(1)

    right_resp = client.post(
        f"/lessons/{slug}/quiz/answer",
        data={
            "question_id": seeded["question_id"],
            "option_id": seeded["correct_option_id"],
            "quiz_state": updated_state,
            "csrf_token": csrf,
        },
        headers={"HX-Request": "true"},
    )
    assert right_resp.status_code == 200
    assert "Resposta correta!" in right_resp.text

    final_state_match = re.search(r'name="quiz_state"\s+value="([^"]+)"', right_resp.text)
    assert final_state_match is not None
    final_state = final_state_match.group(1)

    # 3. Conclui como visitante (sem gravar QuizAttempt no banco)
    complete_resp = client.post(
        f"/lessons/{slug}/quiz/complete",
        data={"quiz_state": final_state, "csrf_token": csrf},
    )
    assert complete_resp.status_code == 200
    assert "1" in complete_resp.text
    assert "modo visitante" in complete_resp.text

    session_factory = get_session_factory()
    with session_factory() as db:
        assert db.query(QuizAttempt).count() == 0


def test_authenticated_quiz_completion_records_private_attempt(client: TestClient) -> None:
    """Quando autenticado, conclusão de quiz grava QuizAttempt vinculada ao usuário."""
    seeded = _seed_validated_lesson_and_quiz(include_unvalidated=False)
    slug = seeded["lesson_slug"]

    reg_page = client.get("/auth/register")
    reg_csrf = _extract_csrf(reg_page.text)
    client.post(
        "/auth/register",
        data={
            "email": "estudante_quiz@exemplo.org",
            "password": "SenhaSegura123",
            "privacy_accepted": "true",
            "csrf_token": reg_csrf,
        },
        follow_redirects=True,
    )

    quiz_page = client.get(f"/lessons/{slug}/quiz")
    csrf = _extract_csrf(quiz_page.text)
    state_token = re.search(r'name="quiz_state"\s+value="([^"]+)"', quiz_page.text).group(1)  # type: ignore[union-attr]

    ans = client.post(
        f"/lessons/{slug}/quiz/answer",
        data={
            "question_id": seeded["question_id"],
            "option_id": seeded["correct_option_id"],
            "quiz_state": state_token,
            "csrf_token": csrf,
        },
        headers={"HX-Request": "true"},
    )
    final_state = re.search(r'name="quiz_state"\s+value="([^"]+)"', ans.text).group(1)  # type: ignore[union-attr]

    done = client.post(
        f"/lessons/{slug}/quiz/complete",
        data={"quiz_state": final_state, "csrf_token": csrf},
    )
    assert done.status_code == 200
    assert "salva de forma privada" in done.text

    session_factory = get_session_factory()
    with session_factory() as db:
        assert db.query(QuizAttempt).count() == 1


def test_demo_content_only_visible_when_explicitly_enabled_and_badged(
    monkeypatch,
    client: TestClient,
) -> None:
    """Garante que dados demonstrativos só apareçam se ENABLE_DEMO_CONTENT=true e com aviso."""
    from nheengatupi.core.config import get_settings

    _seed_validated_lesson_and_quiz(include_unvalidated=True)

    monkeypatch.setenv("ENABLE_DEMO_CONTENT", "true")
    get_settings.cache_clear()
    resp = client.get("/lessons")
    assert resp.status_code == 200
    assert "Lição Demonstrativa" in resp.text
    assert "Dado demonstrativo (não autêntico)" in resp.text
    get_settings.cache_clear()
