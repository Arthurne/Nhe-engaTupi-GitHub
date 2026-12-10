"""Rotas HTTP privadas para acompanhamento de progresso (US05) e revisão (US06)."""

import uuid

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.templates import get_templates
from nheengatupi.modules.auth.dependencies import (
    get_current_user,
    get_or_create_csrf_token,
    require_csrf,
    set_csrf_cookie,
)
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.learning.dependencies import get_learning_service
from nheengatupi.modules.learning.service import LearningService
from nheengatupi.modules.progress.dependencies import get_progress_service
from nheengatupi.modules.progress.service import ProgressService

router = APIRouter(tags=["progress"])


@router.get("/progress", response_class=HTMLResponse)
def progress_dashboard_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    progress_service: ProgressService = Depends(get_progress_service),
    settings: Settings = Depends(get_settings),
):
    """Painel individual e privado de progresso, histórico e evolução (US05)."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    dashboard = progress_service.get_dashboard(current_user)
    response = templates.TemplateResponse(
        request=request,
        name="progress/dashboard.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "dashboard": dashboard,
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.get("/review", response_class=HTMLResponse)
def review_index_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    progress_service: ProgressService = Depends(get_progress_service),
    settings: Settings = Depends(get_settings),
):
    """Área privada de revisão de palavras e lições estudadas anteriormente (US06)."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    review_area = progress_service.get_review_area(current_user)
    response = templates.TemplateResponse(
        request=request,
        name="review/index.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "review_area": review_area,
            "marked": request.query_params.get("marked") == "1",
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.post("/review/lessons/{slug}/mark", response_class=HTMLResponse)
def mark_lesson_reviewed_submit(
    request: Request,
    slug: str,
    _: None = Depends(require_csrf),
    current_user: User = Depends(get_current_user),
    learning_service: LearningService = Depends(get_learning_service),
    progress_service: ProgressService = Depends(get_progress_service),
):
    """Registra revisão privada de uma lição estudada pelo usuário."""
    detail = learning_service.get_lesson_detail(slug, step_num=1, user=current_user)
    count = progress_service.mark_lesson_reviewed(
        user=current_user,
        lesson_id=detail.lesson.id,
        lesson_title=detail.lesson.title,
    )
    if request.headers.get("HX-Request") == "true":
        return HTMLResponse(
            f'<span class="badge badge-active">Revisada ({count}x)</span>'
        )
    return RedirectResponse(url="/review?marked=1", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/review/words/{word_id}/mark", response_class=HTMLResponse)
def mark_word_reviewed_submit(
    request: Request,
    word_id: uuid.UUID,
    _: None = Depends(require_csrf),
    current_user: User = Depends(get_current_user),
    progress_service: ProgressService = Depends(get_progress_service),
):
    """Registra revisão privada de uma palavra estudada pelo usuário."""
    count = progress_service.mark_word_reviewed(user=current_user, word_id=word_id)
    if request.headers.get("HX-Request") == "true":
        return HTMLResponse(
            f'<span class="badge badge-active">Revisada ({count}x)</span>'
        )
    return RedirectResponse(url="/review?marked=1", status_code=status.HTTP_303_SEE_OTHER)
