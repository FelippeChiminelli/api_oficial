"""Modelos Pydantic dos endpoints de WhatsApp Cloud API."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

WabaStatus = Literal["active", "disconnected", "error"]


class ConnectRequest(BaseModel):
    """Body do `POST /api/v1/whatsapp/connect`."""

    code: str = Field(..., min_length=1, description="Code retornado pelo Embedded Signup")
    waba_id: str = Field(..., min_length=1, description="WABA ID capturado pelo postMessage")
    phone_number_id: str = Field(
        ..., min_length=1, description="Phone Number ID capturado pelo postMessage"
    )


class ConnectResponse(BaseModel):
    """Resposta do `POST /api/v1/whatsapp/connect`."""

    status: Literal["connected"]
    display_phone_number: str | None = None
    verified_name: str | None = None
    phone_number_id: str
    waba_id: str
    register_result: dict | None = None


class WabaConnection(BaseModel):
    """Item retornado em `GET /api/v1/whatsapp/connections/{empresa_id}`."""

    id: str
    empresa_id: str
    waba_id: str
    phone_number_id: str
    display_phone_number: str | None = None
    verified_name: str | None = None
    status: WabaStatus
    connected_at: datetime
    updated_at: datetime


class DisconnectResponse(BaseModel):
    status: Literal["disconnected"]
    phone_number_id: str
