"""Rotas HTTP para consulta histórico-cultural (US03) e cadastro em rascunho."""

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.exceptions import ConflictError
from nheengatupi.core.templates import get_templates
from nheengatupi.modules.auth.dependencies import (
    get_current_user_optional,
    get_or_create_csrf_token,
    require_csrf,
    require_roles,
    set_csrf_cookie,
)
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.culture.dependencies import get_culture_service
from nheengatupi.modules.culture.schemas import CulturalArticleDraftInput
from nheengatupi.modules.culture.service import CultureService
from nheengatupi.modules.curation.workflow import STATUS_LABELS_PT
from nheengatupi.shared.enums import UserRole

router = APIRouter(prefix="/culture", tags=["culture"])


@router.get("", response_class=HTMLResponse)
def list_cultural_articles(
    request: Request,
    current_user: User | None = Depends(get_current_user_optional),
    culture_service: CultureService = Depends(get_culture_service),
    settings: Settings = Depends(get_settings),
):
    """Lista artigos históricos e culturais validados sem exigir login (UE15)."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    articles = culture_service.list_articles()
    response = templates.TemplateResponse(
        request=request,
        name="culture/list.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "articles": articles,
            "status_labels": STATUS_LABELS_PT,
            "draft_created": request.query_params.get("draft_created") == "1",
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.get("/manage/new", response_class=HTMLResponse)
def new_cultural_draft_page(
    request: Request,
    current_user: User = Depends(require_roles(UserRole.CURATOR, UserRole.ADMIN)),
    settings: Settings = Depends(get_settings),
):
    """Formulário para curadores cadastrarem artigo cultural em estado Rascunho."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    response = templates.TemplateResponse(
        request=request,
        name="culture/new.html",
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
def create_cultural_draft_submit(
    request: Request,
    slug: str = Form(...),
    title: str = Form(...),
    summary: str = Form(...),
    body_text: str = Form(...),
    cultural_region_or_people: str | None = Form(default=None),
    source_reference: str = Form(...),
    usage_context: str = Form(...),
    uncertainty_note: str | None = Form(default=None),
    references_list: str | None = Form(default=None),
    csrf_token: str = Form(...),
    _: None = Depends(require_csrf),
    current_user: User = Depends(require_roles(UserRole.CURATOR, UserRole.ADMIN)),
    culture_service: CultureService = Depends(get_culture_service),
):
    """Cria novo artigo cultural sempre em Rascunho para validação posterior."""
    templates = get_templates()
    try:
        payload = CulturalArticleDraftInput(
            slug=slug,
            title=title,
            summary=summary,
            body_text=body_text,
            cultural_region_or_people=cultural_region_or_people,
            source_reference=source_reference,
            usage_context=usage_context,
            uncertainty_note=uncertainty_note,
            references_list=references_list,
        )
        culture_service.create_draft(payload)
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
            name="culture/new.html",
            context={
                "current_user": current_user,
                "csrf_token": csrf_token,
                "error": error_msg,
            },
            status_code=status_code,
        )

    return RedirectResponse(
        url="/culture?draft_created=1",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/{slug}", response_class=HTMLResponse)
def cultural_article_detail_page(
    request: Request,
    slug: str,
    current_user: User | None = Depends(get_current_user_optional),
    culture_service: CultureService = Depends(get_culture_service),
    settings: Settings = Depends(get_settings),
):
    """Página de leitura cultural exibindo fontes, contexto, incertezas e status."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    article = culture_service.get_article(slug)
    response = templates.TemplateResponse(
        request=request,
        name="culture/detail.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "article": article,
            "status_label": STATUS_LABELS_PT.get(
                article.validation_status,
                article.validation_status.value,
            ),
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response
