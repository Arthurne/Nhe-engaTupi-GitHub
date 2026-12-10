"""Testes BDD e de integração para Etapa 5: US02 (tentativas/backend), US05 e US06."""

import re

from fastapi.testclient import TestClient

from nheengatupi.core.database import get_session_factory
from nheengatupi.core.security import hash_password
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.learning.models import Lesson, LessonStep, VocabularyWord
from nheengatupi.modules.quizzes.models import (
    QuizAnswerRecord,
    QuizAttempt,
    QuizOption,
    QuizQuestion,
)
from nheengatupi.shared.enums import UserRole, ValidationStatus
from nheengatupi.shared.mixins import utc_now


def _extract_csrf(html: str) -> str:
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match is not None
    return match.group(1)


def _register_and_login(client: TestClient, email: str, password: str) -> str:
    reg_page = client.get("/auth/register")
    csrf = _extract_csrf(reg_page.text)
    resp = client.post(
        "/auth/register",
        data={
            "email": email,
            "password": password,
            "privacy_accepted": "true",
            "csrf_token": csrf,
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    return _extract_csrf(resp.text)


def _seed_two_lessons_with_quiz_and_vocab() -> dict[str, str]:
    session_factory = get_session_factory()
    with session_factory() as db:
        l1 = Lesson(
            slug="licao-et5-1",
            title="Lição 1 (Etapa 5)",
            summary="Primeira lição de teste com quiz e vocabulário.",
            category="Introdução",
            level_order=1,
            source_reference="Fonte QA",
            usage_context="Teste US02/US05/US06",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Equipe QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        l2 = Lesson(
            slug="licao-et5-2",
            title="Lição 2 (Etapa 5)",
            summary="Segunda lição de teste para acompanhar andamento.",
            category="Introdução",
            level_order=2,
            source_reference="Fonte QA",
            usage_context="Teste US05",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Equipe QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        db.add_all([l1, l2])
        db.flush()

        for lesson in (l1, l2):
            db.add(
                LessonStep(
                    lesson_id=lesson.id,
                    step_order=1,
                    title="Etapa única",
                    content_body="Conteúdo introdutório de teste.",
                    source_reference="Fonte QA",
                    usage_context="Etapa 1",
                    validation_status=ValidationStatus.VALIDADO,
                    validated_by="Equipe QA",
                    validated_at=utc_now(),
                    is_demo_data=False,
                )
            )

        word = VocabularyWord(
            lesson_id=l1.id,
            word_tupi="[termo-et5]",
            normalized_word="termo-et5",
            translation_pt="Significado Etapa 5",
            source_reference="Fonte QA",
            usage_context="Revisão de vocabulário",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Equipe QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        q1 = QuizQuestion(
            lesson_id=l1.id,
            question_order=1,
            prompt="Qual é o significado de [termo-et5]?",
            explanation_text="O registro [termo-et5] corresponde a Significado Etapa 5.",
            source_reference="Fonte QA",
            usage_context="Prática",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Equipe QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        db.add_all([word, q1])
        db.flush()

        opt_ok = QuizOption(
            question_id=q1.id,
            option_order=1,
            option_text="Significado Etapa 5",
            is_correct=True,
        )
        opt_bad = QuizOption(
            question_id=q1.id,
            option_order=2,
            option_text="Alternativa incorreta",
            is_correct=False,
        )
        db.add_all([opt_ok, opt_bad])
        db.commit()

        return {
            "l1_slug": l1.slug,
            "l2_slug": l2.slug,
            "word_id": str(word.id),
            "q1_id": str(q1.id),
            "opt_ok_id": str(opt_ok.id),
            "opt_bad_id": str(opt_bad.id),
        }


def test_us02_multiple_attempts_backend_scoring_and_question_bank_draft(
    client: TestClient,
) -> None:
    """Testa tentativas múltiplas, cálculo de pontuação no backend e rascunho de questão."""
    seeded = _seed_two_lessons_with_quiz_and_vocab()
    slug = seeded["l1_slug"]

    # Listagem pública de quizzes disponíveis
    q_list = client.get("/quizzes")
    assert q_list.status_code == 200
    assert "Lição 1 (Etapa 5)" in q_list.text

    csrf = _register_and_login(client, "aluno_quiz_et5@exemplo.org", "SenhaForte123")

    # Tentativa #1: responde incorretamente e finaliza (0/1 = 0%)
    page1 = client.get(f"/lessons/{slug}/quiz")
    assert page1.status_code == 200
    assert "Tentativa atual: #1" in page1.text
    attempt1_id = re.search(r'name="attempt_id"\s+value="([^"]+)"', page1.text).group(1)  # type: ignore[union-attr]

    ans_bad = client.post(
        f"/lessons/{slug}/quiz/answer",
        data={
            "question_id": seeded["q1_id"],
            "option_id": seeded["opt_bad_id"],
            "attempt_id": attempt1_id,
            "csrf_token": csrf,
        },
        headers={"HX-Request": "true"},
    )
    assert ans_bad.status_code == 200
    assert "Ainda não é esta alternativa" in ans_bad.text

    # Mesmo que alguém tente passar quiz_state vazio/diferente, pontuação vem do banco (0%)
    done1 = client.post(
        f"/lessons/{slug}/quiz/complete",
        data={"attempt_id": attempt1_id, "quiz_state": "", "csrf_token": csrf},
    )
    assert done1.status_code == 200
    assert "0%" in done1.text
    assert "Tentativa #1" in done1.text

    # Tentativa #2 (?new=1): erra primeiro, depois corrige para opção certa (1/1 = 100%)
    page2 = client.get(f"/lessons/{slug}/quiz?new=1")
    assert "Tentativa atual: #2" in page2.text
    assert "Tentativa #1: 0/1 (0%)" in page2.text
    attempt2_id = re.search(r'name="attempt_id"\s+value="([^"]+)"', page2.text).group(1)  # type: ignore[union-attr]
    assert attempt2_id != attempt1_id

    client.post(
        f"/lessons/{slug}/quiz/answer",
        data={
            "question_id": seeded["q1_id"],
            "option_id": seeded["opt_bad_id"],
            "attempt_id": attempt2_id,
            "csrf_token": csrf,
        },
        headers={"HX-Request": "true"},
    )
    client.post(
        f"/lessons/{slug}/quiz/answer",
        data={
            "question_id": seeded["q1_id"],
            "option_id": seeded["opt_ok_id"],
            "attempt_id": attempt2_id,
            "csrf_token": csrf,
        },
        headers={"HX-Request": "true"},
    )

    done2 = client.post(
        f"/lessons/{slug}/quiz/complete",
        data={"attempt_id": attempt2_id, "quiz_state": "", "csrf_token": csrf},
    )
    assert done2.status_code == 200
    assert "100%" in done2.text
    assert "Tentativa #2" in done2.text

    session_factory = get_session_factory()
    with session_factory() as db:
        assert db.query(QuizAttempt).count() == 2
        records = db.query(QuizAnswerRecord).all()
        assert any(r.attempt_count == 2 and r.is_correct for r in records)

    # Curador cadastra nova questão em Rascunho e estudante comum é bloqueado (403)
    assert client.get(f"/lessons/{slug}/quiz/manage/new").status_code == 403
    with session_factory() as db:
        curator = User(
            email="curador_quiz@exemplo.org",
            display_name="Curador Quiz",
            password_hash=hash_password("SenhaForte123"),
            role=UserRole.CURATOR,
            is_active=True,
        )
        db.add(curator)
        db.commit()
    client.post("/auth/logout", data={"csrf_token": csrf})
    login_page = client.get("/auth/login")
    cur_resp = client.post(
        "/auth/login",
        data={
            "email": "curador_quiz@exemplo.org",
            "password": "SenhaForte123",
            "csrf_token": _extract_csrf(login_page.text),
        },
        follow_redirects=True,
    )
    cur_csrf = _extract_csrf(cur_resp.text)
    new_q_resp = client.post(
        f"/lessons/{slug}/quiz/manage/new",
        data={
            "prompt": "Questão rascunho não validada ainda?",
            "correct_option": "Sim",
            "distractor_1": "Não",
            "explanation_text": "Explicação em revisão editorial.",
            "source_reference": "Fonte Editorial",
            "usage_context": "Contexto",
            "csrf_token": cur_csrf,
        },
        follow_redirects=True,
    )
    assert new_q_resp.status_code == 200
    assert "estado <strong>Rascunho</strong>" in new_q_resp.text
    assert "Questão rascunho não validada ainda?" not in new_q_resp.text


def test_us05_us06_progress_history_review_and_cross_user_isolation(client: TestClient) -> None:
    """Testa painel de progresso, histórico, revisão privada e isolamento entre usuários."""
    seeded = _seed_two_lessons_with_quiz_and_vocab()

    # Visitante sem autenticação é bloqueado em /progress e /review
    assert client.get("/progress").status_code == 401
    assert client.get("/review").status_code == 401

    # Usuário A inicia e verifica estados vazios antes de estudar
    csrf_a = _register_and_login(client, "estudante_a@exemplo.org", "SenhaForteA1")
    empty_prog = client.get("/progress")
    assert empty_prog.status_code == 200
    assert "não comprova fluência" in empty_prog.text
    assert "ainda não possui registros de aprendizagem" in empty_prog.text

    empty_rev = client.get("/review")
    assert empty_rev.status_code == 200
    assert "Ainda não há conteúdos para revisar" in empty_rev.text

    # Usuário A estuda e conclui Lição 1, inicia Lição 2 e conclui Quiz da Lição 1
    client.get(f"/lessons/{seeded['l1_slug']}?step=1")
    client.post(
        f"/lessons/{seeded['l1_slug']}/complete",
        data={"csrf_token": csrf_a},
    )
    client.get(f"/lessons/{seeded['l2_slug']}?step=1")

    quiz_page = client.get(f"/lessons/{seeded['l1_slug']}/quiz")
    attempt_id = re.search(r'name="attempt_id"\s+value="([^"]+)"', quiz_page.text).group(1)  # type: ignore[union-attr]
    client.post(
        f"/lessons/{seeded['l1_slug']}/quiz/answer",
        data={
            "question_id": seeded["q1_id"],
            "option_id": seeded["opt_ok_id"],
            "attempt_id": attempt_id,
            "csrf_token": csrf_a,
        },
        headers={"HX-Request": "true"},
    )
    client.post(
        f"/lessons/{seeded['l1_slug']}/quiz/complete",
        data={"attempt_id": attempt_id, "quiz_state": "", "csrf_token": csrf_a},
    )

    # Verifica painel de progresso do Usuário A (UE14, histórico, concluídas, em andamento)
    prog_a = client.get("/progress")
    assert prog_a.status_code == 200
    assert "1 / 2" in prog_a.text
    assert "50%" in prog_a.text
    assert "Lição 1 (Etapa 5)" in prog_a.text
    assert "Lição 2 (Etapa 5)" in prog_a.text
    assert "Retomar etapa 1" in prog_a.text
    assert "Concluiu o quiz" in prog_a.text
    assert "Privado por padrão" in prog_a.text
    assert "não comprova fluência" in prog_a.text

    # Usuário A acessa Revisão, marca lição e palavra como revisadas
    rev_a = client.get("/review")
    assert rev_a.status_code == 200
    assert "Lição 1 (Etapa 5)" in rev_a.text
    assert "[termo-et5]" in rev_a.text

    mark_l = client.post(
        f"/review/lessons/{seeded['l1_slug']}/mark",
        data={"csrf_token": csrf_a},
        headers={"HX-Request": "true"},
    )
    assert mark_l.status_code == 200
    assert "Revisada (1x)" in mark_l.text

    mark_w = client.post(
        f"/review/words/{seeded['word_id']}/mark",
        data={"csrf_token": csrf_a},
        headers={"HX-Request": "true"},
    )
    assert mark_w.status_code == 200
    assert "Revisada (1x)" in mark_w.text

    # Usuário B faz login: seu progresso e revisão devem estar 100% isolados de A
    client.post("/auth/logout", data={"csrf_token": csrf_a})
    csrf_b = _register_and_login(client, "estudante_b@exemplo.org", "SenhaForteB1")

    prog_b = client.get("/progress")
    assert prog_b.status_code == 200
    assert "ainda não possui registros de aprendizagem" in prog_b.text
    assert "Concluiu o quiz" not in prog_b.text

    rev_b = client.get("/review")
    assert rev_b.status_code == 200
    assert "Ainda não há conteúdos para revisar" in rev_b.text
    assert "[termo-et5]" not in rev_b.text

    # Usuário B não pode revisar lição ou palavra que apenas Usuário A estudou
    assert (
        client.post(
            f"/review/lessons/{seeded['l1_slug']}/mark",
            data={"csrf_token": csrf_b},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/review/words/{seeded['word_id']}/mark",
            data={"csrf_token": csrf_b},
        ).status_code
        == 404
    )
