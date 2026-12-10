"""Rotas HTTP para módulos, lições, retomada, conclusão e rascunhos (US01 / UE15)."""

from fastapi import APIRouter, Depends, Form, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.database import get_db
from nheengatupi.core.exceptions import ConflictError
from nheengatupi.core.templates import get_templates
from nheengatupi.modules.auth.dependencies import (
    get_current_user,
    get_current_user_optional,
    get_or_create_csrf_token,
    require_csrf,
    require_roles,
    set_csrf_cookie,
)
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.learning.dependencies import get_learning_service
from nheengatupi.modules.learning.schemas import LessonDraftInput
from nheengatupi.modules.learning.service import LearningService
from nheengatupi.modules.premium.service import PremiumService
from nheengatupi.shared.enums import UserRole

router = APIRouter(prefix="/lessons", tags=["learning"])


@router.get("", response_class=HTMLResponse)
def list_lessons_page(
    request: Request,
    module: str | None = Query(default=None),
    current_user: User | None = Depends(get_current_user_optional),
    learning_service: LearningService = Depends(get_learning_service),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Lista módulos e lições disponíveis sem exigir cadastro para conteúdo básico (UE15)."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    catalog = learning_service.list_catalog(user=current_user, module_slug=module)
    has_premium = PremiumService(db).user_has_premium_access(current_user)
    response = templates.TemplateResponse(
        request=request,
        name="learning/list.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "catalog": catalog,
            "lessons": catalog.lessons,
            "has_premium": has_premium,
            "draft_created": request.query_params.get("draft_created") == "1",
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.get("/manage/new", response_class=HTMLResponse)
def new_lesson_draft_page(
    request: Request,
    current_user: User = Depends(require_roles(UserRole.CURATOR, UserRole.ADMIN)),
    settings: Settings = Depends(get_settings),
):
    """Exibe formulário restrito a curadores para cadastrar lição em Rascunho."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    response = templates.TemplateResponse(
        request=request,
        name="learning/new.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "error": None,
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.post("/manage/new", response_class=HTMLResponse)
def create_lesson_draft_submit(
    request: Request,
    slug: str = Form(...),
    title: str = Form(...),
    summary: str = Form(...),
    category: str = Form(default="Introdução"),
    level_order: int = Form(default=1),
    source_reference: str = Form(...),
    usage_context: str = Form(...),
    linguistic_variant: str | None = Form(default=None),
    csrf_token: str = Form(...),
    _: None = Depends(require_csrf),
    current_user: User = Depends(require_roles(UserRole.CURATOR, UserRole.ADMIN)),
    learning_service: LearningService = Depends(get_learning_service),
):
    """Cria nova lição mantendo status inicial Rascunho até validação humana."""
    templates = get_templates()
    try:
        payload = LessonDraftInput(
            slug=slug,
            title=title,
            summary=summary,
            category=category,
            level_order=level_order,
            source_reference=source_reference,
            usage_context=usage_context,
            linguistic_variant=linguistic_variant,
        )
        learning_service.create_draft_lesson(payload)
    except (ValidationError, ConflictError) as exc:
        error_msg = (
            exc.errors()[0].get("msg", "Dados inválidos.")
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
            name="learning/new.html",
            context={
                "current_user": current_user,
                "csrf_token": csrf_token,
                "error": error_msg,
            },
            status_code=status_code,
        )

    return RedirectResponse(
        url="/lessons?draft_created=1",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/{slug}", response_class=HTMLResponse)
def lesson_detail_page(
    request: Request,
    slug: str,
    step: int | None = Query(default=None, ge=1),
    current_user: User | None = Depends(get_current_user_optional),
    learning_service: LearningService = Depends(get_learning_service),
    settings: Settings = Depends(get_settings),
):
    """Exibe lição com retomada automática, áudios associados e navegação entre etapas."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    detail = learning_service.get_lesson_detail(
        slug,
        step_num=step,
        user=current_user,
        record_visit=True,
    )
    response = templates.TemplateResponse(
        request=request,
        name="learning/detail.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "detail": detail,
            "just_completed": request.query_params.get("completed") == "1",
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.post("/{slug}/complete", response_class=HTMLResponse)
def complete_lesson_submit(
    request: Request,
    slug: str,
    _: None = Depends(require_csrf),
    current_user: User = Depends(get_current_user),
    learning_service: LearningService = Depends(get_learning_service),
):
    """Registra conclusão da lição para a pessoa usuária autenticada."""
    learning_service.complete_lesson(slug, user=current_user)
    if request.headers.get("HX-Request") == "true":
        return HTMLResponse(
            '<div class="alert alert-success" role="status">'
            "Lição marcada como concluída em seu registro privado."
            "</div>"
        )
    return RedirectResponse(
        url=f"/lessons/{slug}?completed=1",
        status_code=status.HTTP_303_SEE_OTHER,
    )
