"""Testes de integração do módulo de curadoria e sinalização de conteúdo (UE03, UE13)."""

import re
from types import SimpleNamespace

from fastapi.testclient import TestClient

from nheengatupi.core.database import get_session_factory
from nheengatupi.core.security import hash_password
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.curation.models import CurationAuditLog, ReportStatus, ReportTargetType
from nheengatupi.modules.curation.service import CurationService
from nheengatupi.shared.enums import UserRole, ValidationStatus


def _extract_csrf(html: str) -> str:
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match is not None
    return match.group(1)


def _create_user_with_role(email: str, password: str, role: UserRole, display_name: str) -> User:
    session_factory = get_session_factory()
    with session_factory() as db:
        user = User(
            email=email,
            display_name=display_name,
            password_hash=hash_password(password),
            role=role,
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user


def _login_as(client: TestClient, email: str, password: str) -> str:
    page = client.get("/auth/login")
    csrf = _extract_csrf(page.text)
    resp = client.post(
        "/auth/login",
        data={"email": email, "password": password, "csrf_token": csrf},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    return _extract_csrf(resp.text)


def test_visitor_can_submit_content_report_without_login(client: TestClient) -> None:
    """Permite que visitante sem conta sinalize erro ou problema cultural (UE13 / UE15)."""
    form_page = client.get(
        "/curation/report?target_type=dictionary_entry&target_reference=Verbete+Exemplo"
    )
    assert form_page.status_code == 200
    csrf = _extract_csrf(form_page.text)

    htmx_resp = client.post(
        "/curation/report",
        data={
            "target_type": "dictionary_entry",
            "target_reference": "Verbete Exemplo",
            "description": "Falta indicação da variante histórica e da fonte bibliográfica.",
            "csrf_token": csrf,
        },
        headers={"HX-Request": "true"},
    )
    assert htmx_resp.status_code == 200
    assert "sinalização foi registrada com sucesso" in htmx_resp.text


def test_curation_queue_restricts_access_and_tracks_resolution(client: TestClient) -> None:
    """Restringe fila de curadoria a curadores/admins e exige nota para resolver ocorrência."""
    # 1. Visitante cria sinalização
    form_page = client.get("/curation/report")
    anon_csrf = _extract_csrf(form_page.text)
    client.post(
        "/curation/report",
        data={
            "target_type": "cultural_article",
            "target_reference": "Artigo Introdutório",
            "description": "Sugestão de inclusão de referência bibliográfica complementar.",
            "csrf_token": anon_csrf,
        },
    )

    # 2. Visitante e estudante comum não podem acessar /curation/reports
    assert client.get("/curation/reports").status_code == 401

    _create_user_with_role("aluno@exemplo.org", "SenhaForte123", UserRole.STUDENT, "Aluno")
    _login_as(client, "aluno@exemplo.org", "SenhaForte123")
    assert client.get("/curation/reports").status_code == 403

    # 3. Curador autenticado visualiza e atualiza sinalização
    _create_user_with_role("curadora@exemplo.org", "SenhaForte123", UserRole.CURATOR, "Curadora")
    client.post("/auth/logout", data={"csrf_token": _extract_csrf(client.get("/").text)})
    curator_csrf = _login_as(client, "curadora@exemplo.org", "SenhaForte123")

    queue = client.get("/curation/reports")
    assert queue.status_code == 200
    assert "Artigo Introdutório" in queue.text
    # Garante que e-mails não aparecem na fila pública de triagem
    assert "aluno@exemplo.org" not in queue.text

    match = re.search(r'action="/curation/reports/([0-9a-f-]+)/status"', queue.text)
    assert match is not None
    report_id = match.group(1)

    # Resolver sem nota deve falhar com 422
    missing_note = client.post(
        f"/curation/reports/{report_id}/status",
        data={
            "new_status": ReportStatus.RESOLVED.value,
            "resolution_note": "",
            "csrf_token": curator_csrf,
        },
    )
    assert missing_note.status_code == 422
    assert "justificativa" in missing_note.text

    # Resolver com nota válida funciona
    resolved = client.post(
        f"/curation/reports/{report_id}/status",
        data={
            "new_status": ReportStatus.RESOLVED.value,
            "resolution_note": "Referência conferida e corrigida pela curadoria.",
            "csrf_token": curator_csrf,
        },
        follow_redirects=True,
    )
    assert resolved.status_code == 200
    assert "Status da sinalização atualizado" in resolved.text
    assert "Referência conferida e corrigida pela curadoria." in resolved.text


def test_curation_service_records_audit_log_on_status_transition(client: TestClient) -> None:
    """Verifica que transições editoriais gravam histórico em CurationAuditLog."""
    curator = _create_user_with_role(
        "revisora@exemplo.org", "SenhaForte123", UserRole.CURATOR, "Profa. Revisora"
    )
    item = SimpleNamespace(
        source_reference="Referência Acadêmica Validada",
        usage_context="Uso didático inicial",
        linguistic_variant="Tupi Antigo",
        validation_status=ValidationStatus.PENDENTE_VALIDACAO,
        validated_by=None,
        validated_at=None,
        is_demo_data=False,
    )

    session_factory = get_session_factory()
    with session_factory() as db:
        service = CurationService(db)
        service.transition_content_status(
            item=item,
            target_type=ReportTargetType.CULTURAL_ARTICLE,
            target_reference="artigo-1",
            target_status=ValidationStatus.VALIDADO,
            reviewer=curator,
            note="Fonte conferida.",
        )
        db.commit()

        logs = db.query(CurationAuditLog).all()
        assert len(logs) == 1
        assert logs[0].from_status == ValidationStatus.PENDENTE_VALIDACAO
        assert logs[0].to_status == ValidationStatus.VALIDADO
        assert item.validated_by == "Profa. Revisora"
        assert item.validated_at is not None
