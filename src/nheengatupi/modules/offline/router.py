"""Rotas HTTP e endpoints PWA para estudo offline e sincronização (US07)."""

import json
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session

from nheengatupi.core.config import Settings, get_settings
from nheengatupi.core.database import get_db
from nheengatupi.core.exceptions import CsrfError
from nheengatupi.core.security import verify_csrf_token
from nheengatupi.core.templates import get_templates
from nheengatupi.modules.auth.dependencies import (
    get_current_user,
    get_or_create_csrf_token,
    set_csrf_cookie,
)
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.offline.schemas import (
    OfflineLogInput,
    OfflineSyncRequest,
    OfflineSyncResponse,
)
from nheengatupi.modules.offline.service import OfflineService

router = APIRouter(tags=["Estudo Offline PWA"])

_STATIC_DIR = Path(__file__).resolve().parents[2] / "static"


async def _parse_json_dict(request: Request) -> dict[str, object]:
    """Lê corpo JSON garantindo HTTP 400 limpo em payloads malformados."""
    try:
        raw_body = await request.json()
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="Payload JSON inválido.") from exc
    if not isinstance(raw_body, dict):
        raise HTTPException(status_code=400, detail="Payload JSON deve ser um objeto.")
    return raw_body


def _verify_json_csrf(
    request: Request,
    payload: dict[str, object],
    current_user: User,
    settings: Settings,
) -> None:
    """Valida token CSRF em endpoints JSON via cabeçalho X-CSRF-Token ou corpo."""
    cookie_token = request.cookies.get(settings.csrf_cookie_name)
    header_token = request.headers.get("X-CSRF-Token")
    body_token = payload.get("csrf_token") if isinstance(payload.get("csrf_token"), str) else None
    submitted_token = header_token or body_token
    if not verify_csrf_token(
        submitted_token,
        cookie_token,
        settings.secret_key,
        binding_id=str(current_user.id),
    ):
        raise CsrfError()


@router.get("/manifest.webmanifest")
def pwa_manifest() -> FileResponse:
    """Serve manifesto Web App (PWA) com metadados neutros e sem PII."""
    return FileResponse(
        _STATIC_DIR / "manifest.webmanifest",
        media_type="application/manifest+json",
    )


@router.get("/sw.js")
def service_worker() -> FileResponse:
    """Serve Service Worker na raiz com escopo '/' e revalidação imediata."""
    return FileResponse(
        _STATIC_DIR / "sw.js",
        media_type="application/javascript",
        headers={
            "Cache-Control": "no-cache",
            "Service-Worker-Allowed": "/",
        },
    )


@router.get("/offline", response_class=HTMLResponse)
def offline_hub_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Response:
    """Central de gerenciamento de pacotes offline, armazenamento local e sincronização."""
    templates = get_templates()
    service = OfflineService(db=db, settings=settings)
    overview = service.get_offline_overview(current_user)
    csrf_token, created = get_or_create_csrf_token(request, settings, user=current_user)
    response = templates.TemplateResponse(
        request=request,
        name="offline/index.html",
        context={
            "current_user": current_user,
            "csrf_token": csrf_token,
            "overview": overview,
        },
    )
    if created:
        set_csrf_cookie(response, csrf_token, settings)
    return response


@router.get("/offline/lessons/{lesson_id}/package.json")
def download_lesson_package(
    lesson_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> JSONResponse:
    """Retorna pacote JSON validado (zero PII) para armazenamento local no IndexedDB."""
    service = OfflineService(db=db, settings=settings)
    package_data = service.build_lesson_package(lesson_id, user=current_user)
    return JSONResponse(
        content=package_data,
        headers={"Cache-Control": "no-store"},
    )


@router.post("/offline/logs")
async def record_offline_download_log(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> JSONResponse:
    """Registra no servidor que o pacote foi armazenado com sucesso no dispositivo."""
    raw_body = await _parse_json_dict(request)
    _verify_json_csrf(request, raw_body, current_user, settings)
    try:
        payload = OfflineLogInput.model_validate(raw_body)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=exc.errors()[0].get("msg", "Dados de log offline inválidos."),
        ) from exc
    service = OfflineService(db=db, settings=settings)
    log = service.record_download_success(current_user, payload)
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "status": "recorded",
            "lesson_id": str(log.lesson_id),
            "content_version": log.content_version,
            "downloaded_at": log.downloaded_at.isoformat(),
        },
    )


@router.post("/offline/logs/{lesson_id}/remove")
async def remove_offline_download_log(
    lesson_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> JSONResponse:
    """Marca remoção do pacote offline no registro do usuário."""
    raw_body = await request.body()
    parsed_body: dict[str, object] = {}
    if raw_body:
        try:
            decoded = json.loads(raw_body.decode("utf-8"))
            if not isinstance(decoded, dict):
                raise HTTPException(status_code=400, detail="JSON inválido.")
            parsed_body = decoded
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise HTTPException(status_code=400, detail="JSON inválido.") from exc
    _verify_json_csrf(request, parsed_body, current_user, settings)
    service = OfflineService(db=db, settings=settings)
    removed = service.remove_offline_package(current_user, lesson_id)
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"status": "removed" if removed else "not_found", "lesson_id": str(lesson_id)},
    )


@router.post("/offline/sync", response_model=OfflineSyncResponse)
async def sync_offline_study(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> OfflineSyncResponse:
    """Sincroniza alterações de estudo offline com resolução determinística de conflitos."""
    raw_body = await _parse_json_dict(request)
    _verify_json_csrf(request, raw_body, current_user, settings)
    try:
        sync_request = OfflineSyncRequest.model_validate(raw_body)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=exc.errors()[0].get("msg", "Dados de sincronização offline inválidos."),
        ) from exc
    service = OfflineService(db=db, settings=settings)
    return service.sync_offline_progress(current_user, sync_request.items)
