"""Esquemas Pydantic para pacotes offline, logs de download e sincronização (US07)."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class OfflineLogInput(BaseModel):
    """Confirmação emitida pelo navegador apenas após gravação local bem-sucedida."""

    lesson_id: uuid.UUID
    content_version: str = Field(min_length=4, max_length=32)
    package_size_bytes: int = Field(ge=0, le=50_000_000)


class OfflineSyncItem(BaseModel):
    """Estado de estudo offline enviado para reconciliação com o servidor."""

    lesson_id: uuid.UUID
    content_version: str = Field(min_length=4, max_length=32)
    status: Literal["in_progress", "completed"]
    last_step_order: int = Field(ge=1, le=500)
    client_updated_at: datetime


class OfflineSyncRequest(BaseModel):
    """Lote de alterações offline a sincronizar."""

    items: list[OfflineSyncItem] = Field(min_length=1, max_length=100)


class OfflineSyncItemResult(BaseModel):
    """Resultado detalhado de reconciliação para cada item sincronizado."""

    lesson_id: uuid.UUID
    lesson_slug: str
    outcome: Literal[
        "applied",
        "merged_with_server",
        "conflict_version_drift",
        "ignored_stale",
        "rejected_ineligible",
    ]
    message: str
    server_status: str | None = None
    server_step_order: int | None = None
    current_content_version: str | None = None


class OfflineSyncResponse(BaseModel):
    """Resumo consolidado da sincronização offline -> servidor."""

    processed_count: int
    conflict_count: int
    results: list[OfflineSyncItemResult]
