"""Dependências FastAPI e rotas HTTP para pontos e metas ajustáveis (US08)."""

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.database import get_db
from nheengatupi.core.templates import get_templates
from nheengatupi.modules.auth.dependencies import (
    get_current_user,
    get_or_create_csrf_token,
    require_csrf,
    set_csrf_cookie,
)
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.gamification.schemas import StudyGoalUpdateInput
from nheengatupi.modules.gamification.service import GamificationService

router = APIRouter(prefix="/goals", tags=["gamification"])


def get_gamification_service(db: Session = Depends(get_db)) -> GamificationService:
    """Injeta GamificationService por requisição."""
    return GamificationService(db=db)


@router.get("", response_class=HTMLResponse)
def goals_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    gamification_service: GamificationService = Depends(get_gamification_service),
    settings: Settings = Depends(get_settings),
):
    """Exibe pontos, meta diária configurável, regras transparentes e histórico (US08)."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    dashboard = gamification_service.get_dashboard(current_user)
    response = templates.TemplateResponse(
        request=request,
        name="gamification/goals.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "dashboard": dashboard,
            "saved": request.query_params.get("saved") == "1",
            "error": None,
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.post("", response_class=HTMLResponse)
def update_goals_submit(
    request: Request,
    daily_lesson_goal: str = Form(...),
    daily_points_goal: str = Form(...),
    csrf_token: str = Form(...),
    _: None = Depends(require_csrf),
    current_user: User = Depends(get_current_user),
    gamification_service: GamificationService = Depends(get_gamification_service),
):
    """Atualiza metas diárias validando faixa sem mensagens punitivas."""
    templates = get_templates()
    try:
        payload = StudyGoalUpdateInput.model_validate(
            {
                "daily_lesson_goal": daily_lesson_goal.strip(),
                "daily_points_goal": daily_points_goal.strip(),
            }
        )
        gamification_service.update_goals(current_user, payload)
    except ValidationError:
        dashboard = gamification_service.get_dashboard(current_user)
        return templates.TemplateResponse(
            request=request,
            name="gamification/goals.html",
            context={
                "current_user": current_user,
                "csrf_token": csrf_token,
                "dashboard": dashboard,
                "saved": False,
                "error": (
                    "Informe valores dentro dos limites recomendados: "
                    "1 a 10 lições/dia e 10 a 200 pontos/dia. Ajuste no seu próprio ritmo."
                ),
            },
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )

    return RedirectResponse(url="/goals?saved=1", status_code=status.HTTP_303_SEE_OTHER)
