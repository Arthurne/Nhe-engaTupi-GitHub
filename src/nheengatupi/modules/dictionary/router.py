"""Rotas HTTP para Dicionário Tupi-Português (US09), Frases (US11) e Curadoria."""

import uuid

from fastapi import APIRouter, Depends, Form, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.exceptions import NotFoundError, ValidationDomainError
from nheengatupi.core.templates import get_templates
from nheengatupi.modules.auth.dependencies import (
    get_current_user_optional,
    get_or_create_csrf_token,
    require_csrf,
    require_roles,
    set_csrf_cookie,
)
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.curation.workflow import ALLOWED_STATUS_TRANSITIONS, STATUS_LABELS_PT
from nheengatupi.modules.dictionary.dependencies import get_dictionary_service
from nheengatupi.modules.dictionary.schemas import (
    DictionaryEntryDraftInput,
    EditorialStatusTransitionInput,
    EverydayPhraseDraftInput,
)
from nheengatupi.modules.dictionary.service import DictionaryService
from nheengatupi.shared.enums import UserRole, ValidationStatus

router = APIRouter(tags=["dictionary"])


@router.get("/dictionary", response_class=HTMLResponse)
def dictionary_search_page(
    request: Request,
    q: str = Query(default=""),
    page: int = Query(default=1, ge=1),
    current_user: User | None = Depends(get_current_user_optional),
    dictionary_service: DictionaryService = Depends(get_dictionary_service),
    settings: Settings = Depends(get_settings),
):
    """Pesquisa no dicionário Tupi-Português com suporte HTMX e paginação (US09)."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    search_error: str | None = None
    try:
        result = dictionary_service.search_dictionary(
            query=q,
            page=page,
            user=current_user,
        )
        status_code = status.HTTP_200_OK
    except ValidationDomainError as exc:
        search_error = exc.message
        status_code = exc.status_code
        result = dictionary_service.search_dictionary(query="", page=1, user=current_user)

    if request.headers.get("HX-Request") == "true":
        return templates.TemplateResponse(
            request=request,
            name="dictionary/_results.html",
            context={"result": result, "search_error": search_error},
            status_code=status_code,
        )

    response = templates.TemplateResponse(
        request=request,
        name="dictionary/index.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "result": result,
            "search_error": search_error,
        },
        status_code=status_code,
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.get("/dictionary/manage", response_class=HTMLResponse)
def dictionary_manage_page(
    request: Request,
    status_filter: ValidationStatus | None = Query(default=None, alias="status"),
    current_user: User = Depends(require_roles(UserRole.CURATOR, UserRole.ADMIN)),
    dictionary_service: DictionaryService = Depends(get_dictionary_service),
    settings: Settings = Depends(get_settings),
):
    """Painel editorial de palavras e frases nos 5 estados de validação."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    entries, phrases = dictionary_service.list_curation_items(status_filter=status_filter)

    response = templates.TemplateResponse(
        request=request,
        name="dictionary/manage.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "entries": entries,
            "phrases": phrases,
            "status_filter": status_filter,
            "status_labels": STATUS_LABELS_PT,
            "allowed_transitions": ALLOWED_STATUS_TRANSITIONS,
            "saved": request.query_params.get("saved") == "1",
            "error": None,
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.get("/dictionary/manage/words/new", response_class=HTMLResponse)
def new_dictionary_word_page(
    request: Request,
    current_user: User = Depends(require_roles(UserRole.CURATOR, UserRole.ADMIN)),
    settings: Settings = Depends(get_settings),
):
    """Formulário de cadastro de verbete sempre iniciado como Rascunho."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    response = templates.TemplateResponse(
        request=request,
        name="dictionary/new_word.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "error": None,
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.post("/dictionary/manage/words/new", response_class=HTMLResponse)
def create_dictionary_word_submit(
    request: Request,
    term_tupi: str = Form(...),
    meaning_pt: str = Form(...),
    grammatical_class: str | None = Form(default=None),
    example_usage: str | None = Form(default=None),
    source_reference: str = Form(...),
    usage_context: str = Form(...),
    linguistic_variant: str | None = Form(default=None),
    uncertainty_note: str | None = Form(default=None),
    csrf_token: str = Form(...),
    _: None = Depends(require_csrf),
    current_user: User = Depends(require_roles(UserRole.CURATOR, UserRole.ADMIN)),
    dictionary_service: DictionaryService = Depends(get_dictionary_service),
):
    """Salva novo verbete em Rascunho preservando grafia e acentuação originais."""
    templates = get_templates()
    try:
        payload = DictionaryEntryDraftInput(
            term_tupi=term_tupi,
            meaning_pt=meaning_pt,
            grammatical_class=grammatical_class,
            example_usage=example_usage,
            source_reference=source_reference,
            usage_context=usage_context,
            linguistic_variant=linguistic_variant,
            uncertainty_note=uncertainty_note,
        )
        dictionary_service.create_draft_entry(payload)
    except ValidationError as exc:
        msg = exc.errors()[0].get("msg", "Verifique os campos preenchidos.")
        return templates.TemplateResponse(
            request=request,
            name="dictionary/new_word.html",
            context={
                "current_user": current_user,
                "csrf_token": csrf_token,
                "error": msg,
            },
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )

    return RedirectResponse(
        url="/dictionary/manage?saved=1",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/dictionary/manage/words/{entry_id}/status", response_class=HTMLResponse)
def transition_dictionary_word_status(
    request: Request,
    entry_id: uuid.UUID,
    target_status: str = Form(...),
    note: str | None = Form(default=None),
    csrf_token: str = Form(...),
    _: None = Depends(require_csrf),
    current_user: User = Depends(require_roles(UserRole.CURATOR, UserRole.ADMIN)),
    dictionary_service: DictionaryService = Depends(get_dictionary_service),
):
    """Executa transição editorial de verbete do dicionário."""
    templates = get_templates()
    try:
        payload = EditorialStatusTransitionInput(
            target_status=ValidationStatus(target_status),
            note=note,
        )
        dictionary_service.transition_entry_status(entry_id, payload, reviewer=current_user)
    except (ValueError, ValidationError, ValidationDomainError, NotFoundError) as exc:
        entries, phrases = dictionary_service.list_curation_items()
        error_msg = exc.message if hasattr(exc, "message") else "Transição inválida."
        status_code = getattr(exc, "status_code", status.HTTP_422_UNPROCESSABLE_CONTENT)
        return templates.TemplateResponse(
            request=request,
            name="dictionary/manage.html",
            context={
                "current_user": current_user,
                "csrf_token": csrf_token,
                "entries": entries,
                "phrases": phrases,
                "status_filter": None,
                "status_labels": STATUS_LABELS_PT,
                "allowed_transitions": ALLOWED_STATUS_TRANSITIONS,
                "saved": False,
                "error": error_msg,
            },
            status_code=status_code,
        )

    return RedirectResponse(
        url="/dictionary/manage?saved=1",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/dictionary/{entry_id}", response_class=HTMLResponse)
def dictionary_entry_detail_page(
    request: Request,
    entry_id: uuid.UUID,
    q: str = Query(default=""),
    page: int = Query(default=1, ge=1),
    current_user: User | None = Depends(get_current_user_optional),
    dictionary_service: DictionaryService = Depends(get_dictionary_service),
    settings: Settings = Depends(get_settings),
):
    """Exibe significado, contexto, variante, fonte e áudio de um verbete validado."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    view = dictionary_service.get_entry_detail(entry_id)
    response = templates.TemplateResponse(
        request=request,
        name="dictionary/detail.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "view": view,
            "back_query": q,
            "back_page": page,
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.get("/phrases", response_class=HTMLResponse)
def phrases_list_page(
    request: Request,
    category: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    current_user: User | None = Depends(get_current_user_optional),
    dictionary_service: DictionaryService = Depends(get_dictionary_service),
    settings: Settings = Depends(get_settings),
):
    """Lista frases cotidianas validadas por categoria com paginação (US11)."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    listing = dictionary_service.list_phrases(category=category, page=page)
    response = templates.TemplateResponse(
        request=request,
        name="phrases/index.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "listing": listing,
            "status_labels": STATUS_LABELS_PT,
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.get("/phrases/manage/new", response_class=HTMLResponse)
def new_phrase_page(
    request: Request,
    current_user: User = Depends(require_roles(UserRole.CURATOR, UserRole.ADMIN)),
    settings: Settings = Depends(get_settings),
):
    """Formulário de cadastro de frase cotidiana sempre em estado Rascunho."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    response = templates.TemplateResponse(
        request=request,
        name="phrases/new_phrase.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "error": None,
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.post("/phrases/manage/new", response_class=HTMLResponse)
def create_phrase_submit(
    request: Request,
    category: str = Form(...),
    phrase_tupi: str = Form(...),
    translation_pt: str = Form(...),
    source_reference: str = Form(...),
    usage_context: str = Form(...),
    linguistic_variant: str | None = Form(default=None),
    uncertainty_note: str | None = Form(default=None),
    csrf_token: str = Form(...),
    _: None = Depends(require_csrf),
    current_user: User = Depends(require_roles(UserRole.CURATOR, UserRole.ADMIN)),
    dictionary_service: DictionaryService = Depends(get_dictionary_service),
):
    """Salva nova frase cotidiana em Rascunho aguardando validação humana."""
    templates = get_templates()
    try:
        payload = EverydayPhraseDraftInput(
            category=category,
            phrase_tupi=phrase_tupi,
            translation_pt=translation_pt,
            source_reference=source_reference,
            usage_context=usage_context,
            linguistic_variant=linguistic_variant,
            uncertainty_note=uncertainty_note,
        )
        dictionary_service.create_draft_phrase(payload)
    except ValidationError as exc:
        msg = exc.errors()[0].get("msg", "Verifique os campos da frase.")
        return templates.TemplateResponse(
            request=request,
            name="phrases/new_phrase.html",
            context={
                "current_user": current_user,
                "csrf_token": csrf_token,
                "error": msg,
            },
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )

    return RedirectResponse(
        url="/dictionary/manage?saved=1",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/phrases/manage/{phrase_id}/status", response_class=HTMLResponse)
def transition_phrase_status(
    request: Request,
    phrase_id: uuid.UUID,
    target_status: str = Form(...),
    note: str | None = Form(default=None),
    csrf_token: str = Form(...),
    _: None = Depends(require_csrf),
    current_user: User = Depends(require_roles(UserRole.CURATOR, UserRole.ADMIN)),
    dictionary_service: DictionaryService = Depends(get_dictionary_service),
):
    """Executa transição editorial de frase cotidiana nos 5 estados."""
    templates = get_templates()
    try:
        payload = EditorialStatusTransitionInput(
            target_status=ValidationStatus(target_status),
            note=note,
        )
        dictionary_service.transition_phrase_status(phrase_id, payload, reviewer=current_user)
    except (ValueError, ValidationError, ValidationDomainError, NotFoundError) as exc:
        entries, phrases = dictionary_service.list_curation_items()
        error_msg = exc.message if hasattr(exc, "message") else "Transição inválida."
        status_code = getattr(exc, "status_code", status.HTTP_422_UNPROCESSABLE_CONTENT)
        return templates.TemplateResponse(
            request=request,
            name="dictionary/manage.html",
            context={
                "current_user": current_user,
                "csrf_token": csrf_token,
                "entries": entries,
                "phrases": phrases,
                "status_filter": None,
                "status_labels": STATUS_LABELS_PT,
                "allowed_transitions": ALLOWED_STATUS_TRANSITIONS,
                "saved": False,
                "error": error_msg,
            },
            status_code=status_code,
        )

    return RedirectResponse(
        url="/dictionary/manage?saved=1",
        status_code=status.HTTP_303_SEE_OTHER,
    )
