"""Dependências FastAPI e rotas HTTP para transparência Premium (US10 / UE05 / UE16)."""

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.database import get_db
from nheengatupi.core.exceptions import NotFoundError, ValidationDomainError
from nheengatupi.core.templates import get_templates
from nheengatupi.modules.auth.dependencies import (
    get_current_user,
    get_current_user_optional,
    get_or_create_csrf_token,
    require_csrf,
    set_csrf_cookie,
)
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.premium.schemas import PremiumSubscribeInput
from nheengatupi.modules.premium.service import PremiumService

router = APIRouter(prefix="/premium", tags=["premium"])


def get_premium_service(db: Session = Depends(get_db)) -> PremiumService:
    """Injeta PremiumService por requisição."""
    return PremiumService(db=db)


@router.get("", response_class=HTMLResponse)
def premium_overview_page(
    request: Request,
    current_user: User | None = Depends(get_current_user_optional),
    premium_service: PremiumService = Depends(get_premium_service),
    settings: Settings = Depends(get_settings),
):
    """Exibe comparativo Gratuito vs. Premium com condições transparentes (US10)."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    overview = premium_service.get_overview(current_user)
    response = templates.TemplateResponse(
        request=request,
        name="premium/index.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "overview": overview,
            "activated": request.query_params.get("activated") == "1",
            "canceled": request.query_params.get("canceled") == "1",
            "error": None,
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.post("/subscribe", response_class=HTMLResponse)
def subscribe_demo_premium(
    request: Request,
    plan_code: str = Form(default="premium_demo"),
    confirm_conditions: bool = Form(default=False),
    csrf_token: str = Form(...),
    _: None = Depends(require_csrf),
    current_user: User = Depends(get_current_user),
    premium_service: PremiumService = Depends(get_premium_service),
):
    """Ativa plano demonstrativo somente após confirmação explícita (sem cobrança real)."""
    templates = get_templates()
    try:
        payload = PremiumSubscribeInput(
            plan_code=plan_code,
            confirm_conditions=confirm_conditions,
        )
        premium_service.activate_demo_premium(current_user, payload)
    except (ValidationError, ValidationDomainError, NotFoundError) as exc:
        overview = premium_service.get_overview(current_user)
        error_message = (
            exc.errors()[0].get("msg", "Verifique os dados informados.")
            if isinstance(exc, ValidationError)
            else exc.message
        )
        status_code = (
            status.HTTP_422_UNPROCESSABLE_CONTENT
            if isinstance(exc, ValidationError)
            else exc.status_code
        )
        return templates.TemplateResponse(
            request=request,
            name="premium/index.html",
            context={
                "current_user": current_user,
                "csrf_token": csrf_token,
                "overview": overview,
                "activated": False,
                "canceled": False,
                "error": error_message,
            },
            status_code=status_code,
        )

    return RedirectResponse(url="/premium?activated=1", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/cancel", response_class=HTMLResponse)
def cancel_premium_submit(
    _: None = Depends(require_csrf),
    current_user: User = Depends(get_current_user),
    premium_service: PremiumService = Depends(get_premium_service),
):
    """Cancela acesso Premium demonstrativo imediatamente."""
    premium_service.cancel_subscription(current_user)
    return RedirectResponse(url="/premium?canceled=1", status_code=status.HTTP_303_SEE_OTHER)
