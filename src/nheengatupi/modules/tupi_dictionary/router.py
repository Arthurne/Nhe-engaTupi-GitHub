"""Rotas HTTP para o Dicionário Tupi — Vocabulário do povo Potiguara da Paraíba."""

from fastapi import APIRouter, Depends, Query, Request, status
from fastapi.responses import HTMLResponse

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.templates import get_templates
from nheengatupi.modules.auth.dependencies import (
    get_current_user_optional,
    get_or_create_csrf_token,
    set_csrf_cookie,
)
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.tupi_dictionary.service import search_tupi_dictionary

router = APIRouter(tags=["tupi-dictionary"])


@router.get("/dicionario", response_class=HTMLResponse)
def tupi_dictionary_page(
    request: Request,
    q: str = Query(default=""),
    categoria: str = Query(default=""),
    lugar_q: str = Query(default=""),
    current_user: User | None = Depends(get_current_user_optional),
    settings: Settings = Depends(get_settings),
):
    """Exibe o Dicionário Tupi–Português (Parte 1) e Nomes de lugares da Paraíba (Parte 2)."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)

    view = search_tupi_dictionary(
        query=q,
        category=categoria,
        place_query=lugar_q,
    )
    status_code = (
        status.HTTP_422_UNPROCESSABLE_CONTENT
        if (view.vocab_error or view.place_error)
        else status.HTTP_200_OK
    )

    if request.headers.get("HX-Request") == "true":
        hx_target = request.headers.get("HX-Target", "")
        if hx_target == "tupi-places-results":
            return templates.TemplateResponse(
                request=request,
                name="tupi_dictionary/_places_results.html",
                context={"view": view},
                status_code=status_code,
            )
        if hx_target == "tupi-vocab-results":
            return templates.TemplateResponse(
                request=request,
                name="tupi_dictionary/_vocab_results.html",
                context={"view": view},
                status_code=status_code,
            )

    response = templates.TemplateResponse(
        request=request,
        name="tupi_dictionary/index.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "view": view,
        },
        status_code=status_code,
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response
