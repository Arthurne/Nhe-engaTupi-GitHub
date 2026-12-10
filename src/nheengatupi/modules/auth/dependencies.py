"""Dependências FastAPI para injeção de serviço de autenticação, usuário atual e CSRF."""

from collections.abc import Callable

from fastapi import Depends, Request
from fastapi.responses import Response
from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.database import get_db
from nheengatupi.core.exceptions import AuthenticationError, AuthorizationError, CsrfError
from nheengatupi.core.security import generate_csrf_token, verify_csrf_token
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.auth.service import AuthService
from nheengatupi.shared.enums import UserRole


def get_auth_service(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthService:
    """Injeta AuthService por requisição."""
    return AuthService(db=db, settings=settings)


def get_current_user_optional(
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
) -> User | None:
    """Retorna usuário autenticado se houver sessão válida, ou None para visitante."""
    raw_token = request.cookies.get(settings.session_cookie_name)
    user = auth_service.resolve_user_from_session_token(raw_token)
    request.state.current_user = user
    return user


def get_current_user(
    current_user: User | None = Depends(get_current_user_optional),
) -> User:
    """Exige usuário autenticado na rota."""
    if current_user is None:
        raise AuthenticationError("Faça login para acessar seus registros pessoais.")
    return current_user


def require_roles(*allowed_roles: UserRole) -> Callable[[User], User]:
    """Cria dependência que restringe o acesso a perfis autorizados."""

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise AuthorizationError("Você não possui perfil autorizado para esta ação.")
        return current_user

    return _checker


def get_or_create_csrf_token(
    request: Request,
    settings: Settings,
    user: User | None = None,
) -> tuple[str, bool]:
    """Obtém token CSRF válido do cookie ou gera um novo vinculado ao escopo atual."""
    binding_id = str(user.id) if user else None
    existing_cookie = request.cookies.get(settings.csrf_cookie_name)
    if existing_cookie and verify_csrf_token(
        existing_cookie,
        existing_cookie,
        settings.secret_key,
        binding_id=binding_id,
    ):
        return existing_cookie, False
    return generate_csrf_token(settings.secret_key, binding_id=binding_id), True


def set_csrf_cookie(response: Response, token: str, settings: Settings) -> None:
    """Anexa cookie CSRF acessível ao template/HTMX sem HttpOnly para double-submit."""
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=token,
        httponly=False,
        samesite="lax",
        secure=settings.session_cookie_secure,
        path="/",
    )


async def require_csrf(
    request: Request,
    current_user: User | None = Depends(get_current_user_optional),
    settings: Settings = Depends(get_settings),
) -> None:
    """Valida token CSRF em requisições mutáveis (formulários HTML e HTMX)."""
    cookie_token = request.cookies.get(settings.csrf_cookie_name)
    submitted_token = request.headers.get("X-CSRF-Token")
    if not submitted_token:
        form_data = await request.form()
        raw_field = form_data.get("csrf_token")
        submitted_token = raw_field if isinstance(raw_field, str) else None

    binding_id = str(current_user.id) if current_user else None
    if not verify_csrf_token(
        submitted_token,
        cookie_token,
        settings.secret_key,
        binding_id=binding_id,
    ):
        raise CsrfError()
