"""Testes BDD e de integração para Etapa 7: US07 (Offline), US08 (Metas) e US10 (Premium)."""

import re

from fastapi.testclient import TestClient

from nheengatupi.core.database import get_session_factory
from nheengatupi.core.security import hash_password
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.learning.models import LearningModule, Lesson, LessonStep, VocabularyWord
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
    assert match is not None, f"Campo '{name}' não encontrado no HTML."
    return match.group(1)


def _create_user_and_login(
    client: TestClient,
    *,
    email: str,
    password: str,
    role: UserRole = UserRole.STUDENT,
) -> str:
    session_factory = get_session_factory()
    with session_factory() as db:
        user = User(
            email=email,
            display_name=f"Pessoa {email.split('@')[0]}",
            password_hash=hash_password(password),
            role=role,
            is_active=True,
        )
        db.add(user)
        db.commit()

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
    return _extract_csrf(resp.text)


def _seed_etapa7_lessons() -> dict[str, str]:
    session_factory = get_session_factory()
    with session_factory() as db:
        module = LearningModule(
            slug="modulo-etapa7-qa",
            title="Módulo QA Etapa 7",
            description="Estrutura técnica de teste",
            display_order=1,
            source_reference="Fonte QA",
            usage_context="Uso em testes",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Curadoria QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        db.add(module)
        db.flush()

        free_lesson = Lesson(
            module_id=module.id,
            slug="licao-gratuita-etapa7",
            title="Lição Gratuita Validada",
            summary="Conteúdo introdutório gratuito",
            category="Introdução",
            level_order=1,
            is_premium=False,
            offline_compatible=True,
            source_reference="Fonte QA Gratuita",
            usage_context="Contexto de estudo básico",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Curadoria QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        premium_lesson = Lesson(
            module_id=module.id,
            slug="licao-premium-etapa7",
            title="Lição Premium Validada",
            summary="Conteúdo avançado marcado como Premium",
            category="Aprofundamento",
            level_order=2,
            is_premium=True,
            offline_compatible=True,
            source_reference="Fonte QA Premium",
            usage_context="Contexto de aprofundamento",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Curadoria QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        draft_lesson = Lesson(
            module_id=module.id,
            slug="licao-rascunho-etapa7",
            title="Lição Rascunho Não Validada",
            summary="Não deve ir para offline",
            category="Rascunho",
            level_order=3,
            is_premium=False,
            offline_compatible=True,
            source_reference="Fonte QA Rascunho",
            usage_context="Contexto interno",
            validation_status=ValidationStatus.RASCUNHO,
            is_demo_data=False,
        )
        db.add_all([free_lesson, premium_lesson, draft_lesson])
        db.flush()

        for idx, les in enumerate([free_lesson, premium_lesson, draft_lesson], start=1):
            db.add(
                LessonStep(
                    lesson_id=les.id,
                    step_order=1,
                    title=f"Etapa única {idx}",
                    content_body="Texto didático de verificação técnica.",
                    tupi_term=f"[termo-{idx}]",
                    portuguese_meaning=f"significado {idx}",
                    source_reference="Fonte QA",
                    usage_context="Uso em testes",
                    validation_status=les.validation_status,
                    validated_by="Curadoria QA"
                    if les.validation_status == ValidationStatus.VALIDADO
                    else None,
                    validated_at=utc_now()
                    if les.validation_status == ValidationStatus.VALIDADO
                    else None,
                    is_demo_data=False,
                )
            )

        vocab = VocabularyWord(
            lesson_id=free_lesson.id,
            word_tupi="[vocabulario-qa]",
            normalized_word="vocabulario-qa",
            translation_pt="termo verificado em teste",
            source_reference="Fonte QA Vocab",
            usage_context="Uso em revisão e offline",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Curadoria QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        db.add(vocab)

        question = QuizQuestion(
            lesson_id=free_lesson.id,
            question_order=1,
            prompt="Qual é a opção correta de teste?",
            explanation_text="Explicação educativa objetiva.",
            source_reference="Fonte QA Quiz",
            usage_context="Verificação",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Curadoria QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        db.add(question)
        db.flush()

        opt_ok = QuizOption(
            question_id=question.id,
            option_order=1,
            option_text="Alternativa correta QA",
            is_correct=True,
        )
        opt_wrong = QuizOption(
            question_id=question.id,
            option_order=2,
            option_text="Alternativa incorreta QA",
            is_correct=False,
        )
        db.add_all([opt_ok, opt_wrong])
        db.commit()

        return {
            "free_lesson_id": str(free_lesson.id),
            "free_slug": free_lesson.slug,
            "premium_lesson_id": str(premium_lesson.id),
            "premium_slug": premium_lesson.slug,
            "draft_lesson_id": str(draft_lesson.id),
            "question_id": str(question.id),
            "opt_ok_id": str(opt_ok.id),
        }


def test_bdd_us08_points_awarded_across_activities_and_adjustable_goals(client: TestClient) -> None:
    """US08: pontuação transparente em lição + quiz + revisão e metas sem punição."""
    ids = _seed_etapa7_lessons()
    csrf = _create_user_and_login(client, email="us08.aluno@example.com", password="SenhaForte!123")

    # 1. Concluir lição gratuita (+10 pts)
    r_lesson = client.post(
        f"/lessons/{ids['free_slug']}/complete",
        data={"csrf_token": csrf},
        follow_redirects=True,
    )
    assert r_lesson.status_code == 200

    # 2. Responder e concluir quiz com 100% de acerto (+5 concluído +5 bônus = +10 pts)
    quiz_page = client.get(f"/lessons/{ids['free_slug']}/quiz")
    assert quiz_page.status_code == 200
    quiz_state = _extract_input_value(quiz_page.text, "quiz_state")
    attempt_id = _extract_input_value(quiz_page.text, "attempt_id")

    r_ans = client.post(
        f"/lessons/{ids['free_slug']}/quiz/answer",
        data={
            "question_id": ids["question_id"],
            "option_id": ids["opt_ok_id"],
            "quiz_state": quiz_state,
            "attempt_id": attempt_id,
            "csrf_token": csrf,
        },
        follow_redirects=True,
    )
    assert r_ans.status_code == 200
    updated_state = _extract_input_value(r_ans.text, "quiz_state")

    r_complete_quiz = client.post(
        f"/lessons/{ids['free_slug']}/quiz/complete",
        data={
            "quiz_state": updated_state,
            "attempt_id": attempt_id,
            "csrf_token": csrf,
        },
        follow_redirects=True,
    )
    assert r_complete_quiz.status_code == 200

    # 3. Registrar revisão de lição (+3 pts)
    r_rev = client.post(
        f"/review/lessons/{ids['free_slug']}/mark",
        data={"csrf_token": csrf},
        follow_redirects=True,
    )
    assert r_rev.status_code == 200

    # 4. Consultar painel de metas e pontuação acumulada (10 + 10 + 3 = 23 pontos)
    goals_resp = client.get("/goals")
    assert goals_resp.status_code == 200
    assert "23 ponto(s)" in goals_resp.text
    assert "Regras transparentes de pontuação" in goals_resp.text

    # 5. Ajuste inválido deve ser recusado com mensagem gentil (422)
    invalid_resp = client.post(
        "/goals",
        data={"daily_lesson_goal": "99", "daily_points_goal": "500", "csrf_token": csrf},
    )
    assert invalid_resp.status_code == 422
    assert "no seu próprio ritmo" in invalid_resp.text

    # 6. Ajuste válido persiste no banco
    valid_resp = client.post(
        "/goals",
        data={"daily_lesson_goal": "3", "daily_points_goal": "40", "csrf_token": csrf},
        follow_redirects=True,
    )
    assert valid_resp.status_code == 200
    assert "Suas metas diárias foram atualizadas com sucesso" in valid_resp.text
    assert "3 lição(ões)/dia" in valid_resp.text


def test_bdd_us10_premium_transparency_confirmation_and_access_gate(client: TestClient) -> None:
    """US10: comparação transparente, 2ª confirmação explícita e proteção de lição Premium."""
    ids = _seed_etapa7_lessons()

    # Visitante visualiza planos com transparência demonstrativa
    public_view = client.get("/premium")
    assert public_view.status_code == 200
    assert "Valor demonstrativo" in public_view.text
    assert "sem cobrança" in public_view.text

    # Usuário gratuito acessa lição gratuita, mas recebe 403 na Premium
    csrf = _create_user_and_login(client, email="us10.aluno@example.com", password="SenhaForte!123")
    assert client.get(f"/lessons/{ids['free_slug']}").status_code == 200
    assert client.get(f"/lessons/{ids['premium_slug']}").status_code == 403

    # Tentativa de ativação sem marcar confirmação explícita deve falhar (422)
    no_confirm = client.post(
        "/premium/subscribe",
        data={"plan_code": "premium_demo", "csrf_token": csrf},
    )
    assert no_confirm.status_code == 422
    assert client.get(f"/lessons/{ids['premium_slug']}").status_code == 403

    # Ativação com confirmação explícita desbloqueia lição Premium
    confirmed = client.post(
        "/premium/subscribe",
        data={
            "plan_code": "premium_demo",
            "confirm_conditions": "true",
            "csrf_token": csrf,
        },
        follow_redirects=True,
    )
    assert confirmed.status_code == 200
    assert "Acesso Premium demonstrativo ativado" in confirmed.text
    assert client.get(f"/lessons/{ids['premium_slug']}").status_code == 200

    # Cancelamento revoga acesso Premium mantendo plano gratuito funcional
    canceled = client.post(
        "/premium/cancel",
        data={"csrf_token": csrf},
        follow_redirects=True,
    )
    assert canceled.status_code == 200
    assert "Assinatura demonstrativa cancelada" in canceled.text
    assert client.get(f"/lessons/{ids['premium_slug']}").status_code == 403
    assert client.get(f"/lessons/{ids['free_slug']}").status_code == 200


def test_bdd_us07_pwa_offline_packages_and_sync_integration(client: TestClient) -> None:
    """US07: manifesto/SW, pacotes validados sem PII, bloqueio de rascunho/Premium e sync."""
    ids = _seed_etapa7_lessons()

    manifest = client.get("/manifest.webmanifest")
    assert manifest.status_code == 200
    assert manifest.json()["short_name"] == "Nhe'engaTupi"

    sw = client.get("/sw.js")
    assert sw.status_code == 200
    assert sw.headers.get("Service-Worker-Allowed") == "/"

    # Requer autenticação para painel offline
    assert client.get("/offline", follow_redirects=False).status_code in (302, 303, 401)

    _create_user_and_login(
        client,
        email="us07.sigilo@example.com",
        password="SenhaForte!123",
    )
    offline_page = client.get("/offline")
    assert offline_page.status_code == 200
    csrf_offline = _extract_csrf(offline_page.text)
    assert "Central de Estudo Offline" in offline_page.text
    assert "Lição Rascunho Não Validada" not in offline_page.text

    # Pacote de lição gratuita validada não contém PII
    pkg_resp = client.get(f"/offline/lessons/{ids['free_lesson_id']}/package.json")
    assert pkg_resp.status_code == 200
    pkg = pkg_resp.json()
    assert pkg["validation_status"] == "validado"
    assert "us07.sigilo@example.com" not in pkg_resp.text
    assert len(pkg["steps"]) == 1

    # Rascunho e Premium bloqueado não podem ser baixados offline
    assert client.get(f"/offline/lessons/{ids['draft_lesson_id']}/package.json").status_code == 403
    assert (
        client.get(f"/offline/lessons/{ids['premium_lesson_id']}/package.json").status_code == 403
    )

    # Registra confirmação de download após gravação local simulada
    log_resp = client.post(
        "/offline/logs",
        json={
            "csrf_token": csrf_offline,
            "lesson_id": ids["free_lesson_id"],
            "content_version": pkg["content_version"],
            "package_size_bytes": len(pkg_resp.content),
        },
    )
    assert log_resp.status_code == 200
    assert log_resp.json()["status"] == "recorded"

    # Sincroniza conclusão realizada offline e verifica reflexo em Progresso e Pontos (+10)
    sync_resp = client.post(
        "/offline/sync",
        json={
            "csrf_token": csrf_offline,
            "items": [
                {
                    "lesson_id": ids["free_lesson_id"],
                    "content_version": pkg["content_version"],
                    "status": "completed",
                    "last_step_order": 1,
                    "client_updated_at": utc_now().isoformat(),
                }
            ],
        },
    )
    assert sync_resp.status_code == 200
    sync_data = sync_resp.json()
    assert sync_data["processed_count"] == 1
    assert sync_data["results"][0]["outcome"] == "applied"
    assert sync_data["results"][0]["server_status"] == "completed"

    goals_after_sync = client.get("/goals")
    assert goals_after_sync.status_code == 200
    assert "10 ponto(s)" in goals_after_sync.text
