"""Rotas HTTP de autenticação, privacidade e exclusão de conta (UE01, UE15, UE18, UE24)."""

import uuid

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.exceptions import AuthenticationError, ConflictError, ValidationDomainError
from nheengatupi.core.security import generate_csrf_token, hash_session_token
from nheengatupi.core.templates import get_templates
from nheengatupi.modules.auth.dependencies import (
    get_auth_service,
    get_current_user,
    get_current_user_optional,
    get_or_create_csrf_token,
    require_csrf,
    set_csrf_cookie,
)
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.auth.schemas import (
    ChangePasswordInput,
    LoginInput,
    PrivacySettingsInput,
    RegisterInput,
)
from nheengatupi.modules.auth.service import AuthService

router = APIRouter(tags=["auth"])


def _set_session_cookie(response: RedirectResponse, raw_token: str, settings: Settings) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=raw_token,
        max_age=settings.session_ttl_hours * 3600,
        httponly=True,
        samesite="lax",
        secure=settings.session_cookie_secure,
        path="/",
    )


@router.get("/auth/register", response_class=HTMLResponse)
def register_page(
    request: Request,
    current_user: User | None = Depends(get_current_user_optional),
    settings: Settings = Depends(get_settings),
):
    """Exibe formulário opcional de cadastro com explicação clara de uso mínimo de dados."""
    if current_user is not None:
        return RedirectResponse(url="/account/privacy", status_code=status.HTTP_303_SEE_OTHER)

    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=None)
    response = templates.TemplateResponse(
        request=request,
        name="auth/register.html",
        context={
            "current_user": None,
            "csrf_token": csrf_token,
            "error": None,
            "form_email": "",
            "form_display_name": "",
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.post("/auth/register", response_class=HTMLResponse)
def register_submit(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    display_name: str | None = Form(default=None),
    privacy_accepted: bool = Form(default=False),
    csrf_token: str = Form(...),
    _: None = Depends(require_csrf),
    auth_service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
):
    """Processa cadastro mínimo, cria sessão segura e redireciona para privacidade."""
    templates = get_templates()
    try:
        payload = RegisterInput(
            email=email,
            password=password,
            display_name=display_name,
            privacy_accepted=privacy_accepted,
        )
        user, raw_token = auth_service.register(payload)
    except ValidationError as exc:
        msg = exc.errors()[0].get("msg", "Verifique os dados informados.")
        return templates.TemplateResponse(
            request=request,
            name="auth/register.html",
            context={
                "current_user": None,
                "csrf_token": csrf_token,
                "error": f"Dados inválidos: {msg}",
                "form_email": email,
                "form_display_name": display_name or "",
            },
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )
    except (ConflictError, ValidationDomainError) as exc:
        return templates.TemplateResponse(
            request=request,
            name="auth/register.html",
            context={
                "current_user": None,
                "csrf_token": csrf_token,
                "error": exc.message,
                "form_email": email,
                "form_display_name": display_name or "",
            },
            status_code=exc.status_code,
        )

    response = RedirectResponse(
        url="/account/privacy?welcome=1",
        status_code=status.HTTP_303_SEE_OTHER,
    )
    _set_session_cookie(response, raw_token, settings)
    new_csrf = generate_csrf_token(settings.secret_key, binding_id=str(user.id))
    set_csrf_cookie(response, new_csrf, settings)
    return response


@router.get("/auth/login", response_class=HTMLResponse)
def login_page(
    request: Request,
    current_user: User | None = Depends(get_current_user_optional),
    settings: Settings = Depends(get_settings),
):
    """Exibe formulário de acesso à conta."""
    if current_user is not None:
        return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)

    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=None)
    response = templates.TemplateResponse(
        request=request,
        name="auth/login.html",
        context={
            "current_user": None,
            "csrf_token": csrf_token,
            "error": None,
            "form_email": "",
            "sessions_revoked": request.query_params.get("sessions_revoked") == "1",
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.post("/auth/login", response_class=HTMLResponse)
def login_submit(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    csrf_token: str = Form(...),
    _: None = Depends(require_csrf),
    auth_service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
):
    """Autentica usuário e inicia sessão com cookie HttpOnly."""
    templates = get_templates()
    try:
        payload = LoginInput(email=email, password=password)
        user, raw_token = auth_service.login(payload)
    except ValidationError:
        return templates.TemplateResponse(
            request=request,
            name="auth/login.html",
            context={
                "current_user": None,
                "csrf_token": csrf_token,
                "error": "Informe um e-mail válido e sua senha.",
                "form_email": email,
            },
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )
    except AuthenticationError as exc:
        return templates.TemplateResponse(
            request=request,
            name="auth/login.html",
            context={
                "current_user": None,
                "csrf_token": csrf_token,
                "error": exc.message,
                "form_email": email,
            },
            status_code=exc.status_code,
        )

    response = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    _set_session_cookie(response, raw_token, settings)
    new_csrf = generate_csrf_token(settings.secret_key, binding_id=str(user.id))
    set_csrf_cookie(response, new_csrf, settings)
    return response


@router.post("/auth/logout")
def logout_submit(
    request: Request,
    _: None = Depends(require_csrf),
    auth_service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
):
    """Encerra sessão autenticada no servidor e limpa cookies."""
    raw_token = request.cookies.get(settings.session_cookie_name)
    auth_service.logout(raw_token)
    response = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie(key=settings.session_cookie_name, path="/")
    anon_csrf = generate_csrf_token(settings.secret_key, binding_id=None)
    set_csrf_cookie(response, anon_csrf, settings)
    return response


@router.get("/auth/forgot-password", response_class=HTMLResponse)
def forgot_password_page(
    request: Request,
    current_user: User | None = Depends(get_current_user_optional),
):
    """Informa com transparência o status da recuperação de senha sem infraestrutura SMTP."""
    templates = get_templates()
    return templates.TemplateResponse(
        request=request,
        name="auth/forgot_password.html",
        context={"current_user": current_user},
    )


@router.get("/account/profile", response_class=HTMLResponse)
def profile_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
):
    """Exibe página de perfil do usuário autenticado, sessões ativas e alteração de senha."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    raw_token = request.cookies.get(settings.session_cookie_name)
    current_token_hash = (
        hash_session_token(raw_token, settings.secret_key) if raw_token else None
    )
    sessions = auth_service.list_active_sessions(current_user)

    response = templates.TemplateResponse(
        request=request,
        name="auth/profile.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "sessions": sessions,
            "current_token_hash": current_token_hash,
            "password_updated": request.query_params.get("password_updated") == "1",
            "session_revoked": request.query_params.get("session_revoked") == "1",
            "error": None,
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.post("/account/password", response_class=HTMLResponse)
def change_password_submit(
    request: Request,
    current_password: str = Form(...),
    new_password: str = Form(...),
    confirm_new_password: str = Form(...),
    csrf_token: str = Form(...),
    _: None = Depends(require_csrf),
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
):
    """Atualiza senha do usuário autenticado e invalida sessões anteriores."""
    templates = get_templates()
    try:
        payload = ChangePasswordInput(
            current_password=current_password,
            new_password=new_password,
            confirm_new_password=confirm_new_password,
        )
        new_token = auth_service.change_password(current_user, payload)
    except (ValidationError, AuthenticationError, ValidationDomainError) as exc:
        if isinstance(exc, ValidationError):
            error_msg = exc.errors()[0].get("msg", "Verifique os dados informados.")
            status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
        else:
            error_msg = exc.message
            status_code = exc.status_code
        sessions = auth_service.list_active_sessions(current_user)
        return templates.TemplateResponse(
            request=request,
            name="auth/profile.html",
            context={
                "current_user": current_user,
                "csrf_token": csrf_token,
                "sessions": sessions,
                "current_token_hash": None,
                "password_updated": False,
                "session_revoked": False,
                "error": error_msg,
            },
            status_code=status_code,
        )

    response = RedirectResponse(
        url="/account/profile?password_updated=1",
        status_code=status.HTTP_303_SEE_OTHER,
    )
    _set_session_cookie(response, new_token, settings)
    return response


@router.post("/account/sessions/revoke-all")
def revoke_all_sessions_submit(
    _: None = Depends(require_csrf),
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
):
    """Encerra todas as sessões ativas da conta e redireciona para login."""
    auth_service.revoke_all_sessions(current_user)
    response = RedirectResponse(
        url="/auth/login?sessions_revoked=1",
        status_code=status.HTTP_303_SEE_OTHER,
    )
    response.delete_cookie(key=settings.session_cookie_name, path="/")
    anon_csrf = generate_csrf_token(settings.secret_key, binding_id=None)
    set_csrf_cookie(response, anon_csrf, settings)
    return response


@router.post("/account/sessions/{session_id}/revoke")
def revoke_single_session_submit(
    request: Request,
    session_id: uuid.UUID,
    _: None = Depends(require_csrf),
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
):
    """Revoga uma sessão específica pertencente ao usuário autenticado."""
    auth_service.revoke_user_session(current_user, session_id)
    if request.headers.get("HX-Request") == "true":
        return HTMLResponse(
            '<div class="alert alert-success" role="status">Sessão encerrada.</div>'
        )
    return RedirectResponse(
        url="/account/profile?session_revoked=1",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/account/privacy", response_class=HTMLResponse)
def privacy_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
):
    """Exibe painel individual de privacidade, consentimento e exclusão de conta (UE01, UE24)."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    response = templates.TemplateResponse(
        request=request,
        name="auth/privacy.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "saved": request.query_params.get("saved") == "1",
            "welcome": request.query_params.get("welcome") == "1",
            "error": None,
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.post("/account/privacy", response_class=HTMLResponse)
def privacy_update(
    request: Request,
    display_name: str | None = Form(default=None),
    allow_progress_sharing: bool = Form(default=False),
    notifications_enabled: bool = Form(default=False),
    csrf_token: str = Form(...),
    _: None = Depends(require_csrf),
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
):
    """Atualiza consentimento e preferências individuais de privacidade."""
    try:
        payload = PrivacySettingsInput(
            display_name=display_name,
            allow_progress_sharing=allow_progress_sharing,
            notifications_enabled=notifications_enabled,
        )
    except ValidationError as exc:
        msg = exc.errors()[0].get("msg", "Verifique os dados informados.")
        raise ValidationDomainError(msg) from exc
    auth_service.update_privacy_settings(current_user, payload)
    if request.headers.get("HX-Request") == "true":
        templates = get_templates()
        return templates.TemplateResponse(
            request=request,
            name="auth/_privacy_saved_banner.html",
            context={"saved": True},
        )
    return RedirectResponse(url="/account/privacy?saved=1", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/account/delete", response_class=HTMLResponse)
def account_delete(
    request: Request,
    confirmation_password: str = Form(...),
    csrf_token: str = Form(...),
    _: None = Depends(require_csrf),
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
):
    """Anonimiza dados pessoais do usuário mediante confirmação de senha (UE01 / LGPD)."""
    templates = get_templates()
    try:
        auth_service.delete_account(current_user, confirmation_password)
    except AuthenticationError as exc:
        return templates.TemplateResponse(
            request=request,
            name="auth/privacy.html",
            context={
                "current_user": current_user,
                "csrf_token": csrf_token,
                "saved": False,
                "welcome": False,
                "error": exc.message,
            },
            status_code=exc.status_code,
        )

    response = RedirectResponse(url="/?account_deleted=1", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie(key=settings.session_cookie_name, path="/")
    anon_csrf = generate_csrf_token(settings.secret_key, binding_id=None)
    set_csrf_cookie(response, anon_csrf, settings)
    return response
