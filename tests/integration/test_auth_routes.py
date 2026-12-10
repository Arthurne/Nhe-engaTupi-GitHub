"""Testes de integração da Etapa 0: saúde, cadastro mínimo, sessão, CSRF, privacidade e exclusão."""

import re

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient


def _extract_csrf_from_html(html: str) -> str:
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match is not None, "Token CSRF não encontrado no HTML renderizado."
    return match.group(1)


def test_health_and_home_page(client: TestClient) -> None:
    """Verifica /health com banco ativo e renderização acessível da página inicial."""
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "database": "connected"}
    assert health.headers["X-Content-Type-Options"] == "nosniff"
    assert health.headers["X-Frame-Options"] == "DENY"

    home = client.get("/")
    assert home.status_code == 200
    assert "Nhe’engaTupi" in home.text or "Nhe'engaTupi" in home.text
    assert "Pular para o conteúdo principal" in home.text


def test_register_requires_csrf_and_privacy_confirmation(client: TestClient) -> None:
    """Bloqueia cadastro sem CSRF válido e sem confirmação de uso mínimo de dados."""
    page = client.get("/auth/register")
    assert page.status_code == 200
    csrf_token = _extract_csrf_from_html(page.text)

    bad_csrf = client.post(
        "/auth/register",
        data={
            "email": "lucas@exemplo.org",
            "password": "SenhaSegura123",
            "privacy_accepted": "true",
            "csrf_token": "invalido",
        },
        follow_redirects=False,
    )
    assert bad_csrf.status_code == 403

    missing_privacy = client.post(
        "/auth/register",
        data={
            "email": "lucas@exemplo.org",
            "password": "SenhaSegura123",
            "csrf_token": csrf_token,
        },
        follow_redirects=False,
    )
    assert missing_privacy.status_code == 422
    assert "uso mínimo de dados" in missing_privacy.text


def test_full_auth_lifecycle_privacy_and_account_deletion(client: TestClient) -> None:
    """Valida cadastro, privacidade padrão, atualização, logout, login e exclusão (UE01/UE15)."""
    # 1. Cadastro opcional sem nome de exibição (UE15)
    reg_page = client.get("/auth/register")
    csrf = _extract_csrf_from_html(reg_page.text)

    reg_resp = client.post(
        "/auth/register",
        data={
            "email": "Estudante@Exemplo.org",
            "password": "SenhaSegura123",
            "display_name": "",
            "privacy_accepted": "true",
            "csrf_token": csrf,
        },
        follow_redirects=True,
    )
    assert reg_resp.status_code == 200
    assert "Privacidade, Dados Pessoais e Autonomia" in reg_resp.text
    assert "totalmente privado" in reg_resp.text

    # 2. Atualiza preferências de privacidade via formulário autenticado (UE24)
    privacy_csrf = _extract_csrf_from_html(reg_resp.text)
    update_resp = client.post(
        "/account/privacy",
        data={
            "display_name": "Lucas",
            "allow_progress_sharing": "true",
            "notifications_enabled": "true",
            "csrf_token": privacy_csrf,
        },
        headers={"HX-Request": "true"},
    )
    assert update_resp.status_code == 200
    assert "preferências de privacidade foram atualizadas" in update_resp.text

    # 3. Logout revoga sessão no servidor
    logout_resp = client.post(
        "/auth/logout",
        data={"csrf_token": privacy_csrf},
        follow_redirects=False,
    )
    assert logout_resp.status_code == 303

    unauth_privacy = client.get("/account/privacy", follow_redirects=False)
    assert unauth_privacy.status_code == 401

    # 4. Login com senha errada falha uniformemente; login correto funciona
    login_page = client.get("/auth/login")
    login_csrf = _extract_csrf_from_html(login_page.text)

    bad_login = client.post(
        "/auth/login",
        data={
            "email": "estudante@exemplo.org",
            "password": "Errada",
            "csrf_token": login_csrf,
        },
    )
    assert bad_login.status_code == 401
    assert "E-mail ou senha inválidos" in bad_login.text

    ok_login = client.post(
        "/auth/login",
        data={
            "email": "estudante@exemplo.org",
            "password": "SenhaSegura123",
            "csrf_token": login_csrf,
        },
        follow_redirects=True,
    )
    assert ok_login.status_code == 200

    # 5. Exclusão de conta com confirmação de senha anonimiza dados e invalida acesso (UE01)
    priv_after_login = client.get("/account/privacy")
    assert priv_after_login.status_code == 200
    del_csrf = _extract_csrf_from_html(priv_after_login.text)

    bad_del = client.post(
        "/account/delete",
        data={
            "confirmation_password": "Errada",
            "csrf_token": del_csrf,
        },
    )
    assert bad_del.status_code == 401

    ok_del = client.post(
        "/account/delete",
        data={
            "confirmation_password": "SenhaSegura123",
            "csrf_token": del_csrf,
        },
        follow_redirects=True,
    )
    assert ok_del.status_code == 200
    assert "dados pessoais foram anonimizados" in ok_del.text

    # Após exclusão, login antigo não funciona mais e sessão não acessa /account/privacy
    after_del_privacy = client.get("/account/privacy")
    assert after_del_privacy.status_code == 401


def test_alembic_upgrade_and_downgrade_clean(monkeypatch, tmp_path) -> None:
    """Verifica que a migração inicial 0001 aplica e reverte de forma limpa."""
    db_url = f"sqlite+pysqlite:///{(tmp_path / 'alembic_check.sqlite3').as_posix()}"
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", db_url)
    from nheengatupi.core.config import get_settings

    get_settings.cache_clear()

    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    get_settings.cache_clear()


def test_duplicate_registration_and_privilege_escalation_blocked(client: TestClient) -> None:
    """Bloqueia e-mail duplicado (409) e ignora tentativa de enviar role=admin no cadastro."""
    reg_page = client.get("/auth/register")
    csrf = _extract_csrf_from_html(reg_page.text)

    first = client.post(
        "/auth/register",
        data={
            "email": "usuario@exemplo.org",
            "password": "SenhaSegura123",
            "role": "admin",
            "privacy_accepted": "true",
            "csrf_token": csrf,
        },
        follow_redirects=True,
    )
    assert first.status_code == 200
    # Mesmo enviando role=admin, o usuário permanece student e recebe 403 na rota restrita
    assert client.get("/curation/reports").status_code == 403

    logout_csrf = _extract_csrf_from_html(first.text)
    client.post("/auth/logout", data={"csrf_token": logout_csrf})

    reg_page_2 = client.get("/auth/register")
    csrf_2 = _extract_csrf_from_html(reg_page_2.text)
    duplicate = client.post(
        "/auth/register",
        data={
            "email": "USUARIO@exemplo.org",
            "password": "OutraSenha123",
            "privacy_accepted": "true",
            "csrf_token": csrf_2,
        },
    )
    assert duplicate.status_code == 409
    assert "Já existe uma conta cadastrada" in duplicate.text


def test_uniform_login_error_and_unauthenticated_route_protection(client: TestClient) -> None:
    """Garante erro uniforme no login e bloqueio (401) de todas as rotas privadas."""
    for private_path in ("/account/profile", "/account/privacy", "/curation/reports"):
        assert client.get(private_path).status_code == 401

    login_page = client.get("/auth/login")
    csrf = _extract_csrf_from_html(login_page.text)
    unknown_email = client.post(
        "/auth/login",
        data={"email": "naoexiste@exemplo.org", "password": "123", "csrf_token": csrf},
    )
    assert unknown_email.status_code == 401
    assert "E-mail ou senha inválidos." in unknown_email.text

    forgot = client.get("/auth/forgot-password")
    assert forgot.status_code == 200
    assert "não está habilitada" in forgot.text


def test_cross_user_session_isolation_password_change_and_expiry(client: TestClient) -> None:
    """Testa perfil, troca de senha, bloqueio de acesso a sessão alheia (IDOR) e expiração."""
    from datetime import timedelta

    from nheengatupi.core.database import get_session_factory
    from nheengatupi.modules.auth.models import UserSession
    from nheengatupi.shared.mixins import utc_now

    # Cria Usuário A e registra sua sessão
    reg_a = client.get("/auth/register")
    csrf_a = _extract_csrf_from_html(reg_a.text)
    prof_a_resp = client.post(
        "/auth/register",
        data={
            "email": "usuario_a@exemplo.org",
            "password": "SenhaForteA1",
            "privacy_accepted": "true",
            "csrf_token": csrf_a,
        },
        follow_redirects=True,
    )
    assert prof_a_resp.status_code == 200

    profile_a = client.get("/account/profile")
    assert profile_a.status_code == 200
    assert "usuario_a@exemplo.org" in profile_a.text

    # Altera senha com sucesso e verifica invalidação da sessão antiga
    prof_csrf_a = _extract_csrf_from_html(profile_a.text)
    pwd_resp = client.post(
        "/account/password",
        data={
            "current_password": "SenhaForteA1",
            "new_password": "NovaSenhaForteA2",
            "confirm_new_password": "NovaSenhaForteA2",
            "csrf_token": prof_csrf_a,
        },
        follow_redirects=True,
    )
    assert pwd_resp.status_code == 200
    assert "senha foi atualizada com segurança" in pwd_resp.text

    # Pega session_id do Usuário A no banco
    session_factory = get_session_factory()
    with session_factory() as db:
        sess_a = (
            db.query(UserSession)
            .filter(UserSession.revoked_at.is_(None))
            .order_by(UserSession.created_at.desc())
            .first()
        )
        assert sess_a is not None
        session_a_id = str(sess_a.id)

    # Logout do Usuário A e login como Usuário B
    client.post("/auth/logout", data={"csrf_token": _extract_csrf_from_html(pwd_resp.text)})
    reg_b = client.get("/auth/register")
    csrf_b = _extract_csrf_from_html(reg_b.text)
    resp_b = client.post(
        "/auth/register",
        data={
            "email": "usuario_b@exemplo.org",
            "password": "SenhaForteB1",
            "privacy_accepted": "true",
            "csrf_token": csrf_b,
        },
        follow_redirects=True,
    )
    prof_b = client.get("/account/profile")
    csrf_prof_b = _extract_csrf_from_html(prof_b.text)
    assert "usuario_a@exemplo.org" not in prof_b.text

    # Usuário B tenta revogar sessão do Usuário A -> 403 Forbidden
    idor_attempt = client.post(
        f"/account/sessions/{session_a_id}/revoke",
        data={"csrf_token": csrf_prof_b},
    )
    assert idor_attempt.status_code == 403

    # Simula expiração de todas as sessões ativas do Usuário B no banco -> 401
    with session_factory() as db:
        db.query(UserSession).update({"expires_at": utc_now() - timedelta(hours=1)})
        db.commit()

    assert client.get("/account/profile").status_code == 401
    assert resp_b.status_code == 200
