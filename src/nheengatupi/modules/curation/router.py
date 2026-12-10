"""Rotas HTTP de sinalização de erros (UE13) e triagem editorial para curadores."""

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
from nheengatupi.modules.curation.dependencies import get_curation_service
from nheengatupi.modules.curation.models import ReportStatus, ReportTargetType
from nheengatupi.modules.curation.schemas import ContentReportCreate, ReportStatusUpdate
from nheengatupi.modules.curation.service import CurationService
from nheengatupi.shared.enums import UserRole

router = APIRouter(prefix="/curation", tags=["curation"])

TARGET_TYPE_LABELS: dict[ReportTargetType, str] = {
    ReportTargetType.LESSON: "Lição",
    ReportTargetType.QUIZ_QUESTION: "Questão de Quiz",
    ReportTargetType.CULTURAL_ARTICLE: "História e Cultura",
    ReportTargetType.AUDIO_ASSET: "Áudio de Pronúncia",
    ReportTargetType.DICTIONARY_ENTRY: "Dicionário Tupi–Português",
    ReportTargetType.EVERYDAY_PHRASE: "Frase Cotidiana",
    ReportTargetType.OTHER: "Outro conteúdo",
}

REPORT_STATUS_LABELS: dict[ReportStatus, str] = {
    ReportStatus.OPEN: "Aberta",
    ReportStatus.REVIEWING: "Em análise",
    ReportStatus.RESOLVED: "Resolvida",
    ReportStatus.DISMISSED: "Arquivada",
}


@router.get("/report", response_class=HTMLResponse)
def report_form_page(
    request: Request,
    target_type: ReportTargetType = Query(default=ReportTargetType.OTHER),
    target_reference: str = Query(default=""),
    current_user: User | None = Depends(get_current_user_optional),
    settings: Settings = Depends(get_settings),
):
    """Exibe canal acessível para sinalizar erros ou problemas culturais (UE13)."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    response = templates.TemplateResponse(
        request=request,
        name="curation/report_form.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "target_types": TARGET_TYPE_LABELS,
            "selected_target_type": target_type,
            "form_target_reference": target_reference,
            "form_description": "",
            "submitted": request.query_params.get("sent") == "1",
            "error": None,
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.post("/report", response_class=HTMLResponse)
def report_submit(
    request: Request,
    target_type: str = Form(default=ReportTargetType.OTHER.value),
    target_reference: str = Form(...),
    description: str = Form(...),
    csrf_token: str = Form(...),
    _: None = Depends(require_csrf),
    current_user: User | None = Depends(get_current_user_optional),
    curation_service: CurationService = Depends(get_curation_service),
):
    """Registra sinalização enviada por estudante ou visitante (UE13)."""
    templates = get_templates()
    try:
        payload = ContentReportCreate(
            target_type=ReportTargetType(target_type),
            target_reference=target_reference,
            description=description,
        )
        curation_service.submit_report(payload, reporter=current_user)
    except (ValidationError, ValueError) as exc:
        if isinstance(exc, ValidationError):
            detail = exc.errors()[0].get("msg", "Verifique os campos preenchidos.")
        else:
            detail = "Tipo de conteúdo informado é inválido."
        return templates.TemplateResponse(
            request=request,
            name="curation/report_form.html",
            context={
                "current_user": current_user,
                "csrf_token": csrf_token,
                "target_types": TARGET_TYPE_LABELS,
                "selected_target_type": ReportTargetType.OTHER,
                "form_target_reference": target_reference,
                "form_description": description,
                "submitted": False,
                "error": f"Não foi possível enviar a sinalização: {detail}",
            },
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )

    if request.headers.get("HX-Request") == "true":
        return templates.TemplateResponse(
            request=request,
            name="curation/_report_submitted.html",
            context={"target_reference": payload.target_reference},
        )
    return RedirectResponse(url="/curation/report?sent=1", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/reports", response_class=HTMLResponse)
def reports_queue_page(
    request: Request,
    status_filter: ReportStatus | None = Query(default=None, alias="status"),
    current_user: User = Depends(require_roles(UserRole.CURATOR, UserRole.ADMIN)),
    curation_service: CurationService = Depends(get_curation_service),
    settings: Settings = Depends(get_settings),
):
    """Lista fila de sinalizações recebidas para revisão editorial (curadores/admins)."""
    templates = get_templates()
    csrf_token, needs_cookie = get_or_create_csrf_token(request, settings, user=current_user)
    reports = curation_service.list_reports(status_filter=status_filter)

    response = templates.TemplateResponse(
        request=request,
        name="curation/reports_list.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "reports": reports,
            "status_filter": status_filter,
            "status_labels": REPORT_STATUS_LABELS,
            "target_type_labels": TARGET_TYPE_LABELS,
            "error": None,
            "updated": request.query_params.get("updated") == "1",
        },
    )
    if needs_cookie:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.post("/reports/{report_id}/status", response_class=HTMLResponse)
def report_update_status(
    request: Request,
    report_id: uuid.UUID,
    new_status: str = Form(...),
    resolution_note: str | None = Form(default=None),
    csrf_token: str = Form(...),
    _: None = Depends(require_csrf),
    current_user: User = Depends(require_roles(UserRole.CURATOR, UserRole.ADMIN)),
    curation_service: CurationService = Depends(get_curation_service),
):
    """Atualiza status e nota de resolução de uma sinalização na fila editorial."""
    templates = get_templates()
    try:
        payload = ReportStatusUpdate(
            status=ReportStatus(new_status),
            resolution_note=resolution_note,
        )
        curation_service.update_report_status(report_id, payload, reviewer=current_user)
    except (ValidationError, ValueError, ValidationDomainError, NotFoundError) as exc:
        reports = curation_service.list_reports()
        error_msg = exc.message if hasattr(exc, "message") else "Dados inválidos para atualização."
        status_code = getattr(
            exc,
            "status_code",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )
        return templates.TemplateResponse(
            request=request,
            name="curation/reports_list.html",
            context={
                "current_user": current_user,
                "csrf_token": csrf_token,
                "reports": reports,
                "status_filter": None,
                "status_labels": REPORT_STATUS_LABELS,
                "target_type_labels": TARGET_TYPE_LABELS,
                "error": error_msg,
                "updated": False,
            },
            status_code=status_code,
        )

    return RedirectResponse(
        url="/curation/reports?updated=1",
        status_code=status.HTTP_303_SEE_OTHER,
    )
