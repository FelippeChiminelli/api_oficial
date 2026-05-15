"""Rotas v1 do fluxo Embedded Signup da Meta Cloud API."""

from __future__ import annotations

from fastapi import APIRouter, Path

from app.core.dependencies import CurrentEmpresaId
from app.core.exceptions import ForbiddenException
from app.models.whatsapp import (
    ConnectRequest,
    ConnectResponse,
    DisconnectResponse,
    WabaConnection,
)
from app.services import meta_graph, waba_service

router = APIRouter(prefix="/whatsapp")


@router.post("/connect", response_model=ConnectResponse)
async def connect_waba(
    body: ConnectRequest,
    empresa_id: CurrentEmpresaId,
) -> ConnectResponse:
    """Conecta um WABA da empresa autenticada a partir do `code` do Embedded Signup."""
    access_token = await meta_graph.exchange_code(body.code)

    details = await meta_graph.get_phone_number_details(
        body.phone_number_id, access_token
    )

    await meta_graph.subscribe_app_to_waba(body.waba_id, access_token)

    register_result = await meta_graph.register_phone_number(
        body.phone_number_id, access_token
    )

    await waba_service.upsert_connection(
        empresa_id=empresa_id,
        waba_id=body.waba_id,
        phone_number_id=body.phone_number_id,
        display_phone_number=details.get("display_phone_number"),
        verified_name=details.get("verified_name"),
        access_token=access_token,
    )

    return ConnectResponse(
        status="connected",
        display_phone_number=details.get("display_phone_number"),
        verified_name=details.get("verified_name"),
        phone_number_id=body.phone_number_id,
        waba_id=body.waba_id,
        register_result=register_result,
    )


@router.get(
    "/connections/{target_empresa_id}", response_model=list[WabaConnection]
)
async def list_connections(
    empresa_id: CurrentEmpresaId,
    target_empresa_id: str = Path(..., description="UUID da empresa"),
) -> list[WabaConnection]:
    """Lista conexões WABA da empresa autenticada.

    O `target_empresa_id` na URL deve bater com o `empresa_id` do JWT.
    """
    if target_empresa_id != empresa_id:
        raise ForbiddenException("Empresa não corresponde ao usuário autenticado")

    rows = await waba_service.list_by_empresa(empresa_id)
    return [WabaConnection(**row) for row in rows]


@router.delete(
    "/disconnect/{phone_number_id}", response_model=DisconnectResponse
)
async def disconnect_waba(
    empresa_id: CurrentEmpresaId,
    phone_number_id: str = Path(..., description="phone_number_id do Cloud API"),
) -> DisconnectResponse:
    """Marca uma conexão como `disconnected` (não deleta o registro)."""
    result = await waba_service.disconnect(
        empresa_id=empresa_id, phone_number_id=phone_number_id
    )
    return DisconnectResponse(**result)
