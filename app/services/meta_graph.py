"""Wrappers httpx para a Graph API da Meta.

Encapsula as 4 chamadas necessárias ao fluxo Embedded Signup:

1. `exchange_code`           — troca o `code` por um access token de longa duração.
2. `get_phone_number_details` — busca `display_phone_number` e `verified_name`.
3. `subscribe_app_to_waba`   — assina o app no webhook do WABA do cliente.
4. `register_phone_number`   — registra o número no Cloud API (`/register`).

Não toca em banco de dados — só HTTP. Erros viram `UpstreamException`.
"""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import get_settings
from app.core.exceptions import UpstreamException

_HTTP_TIMEOUT_SECONDS = 20.0


def _extract_error_detail(response: httpx.Response) -> str:
    """Tenta extrair mensagem útil de um erro da Graph API."""
    try:
        data = response.json()
    except ValueError:
        return response.text[:500]
    error = data.get("error") if isinstance(data, dict) else None
    if isinstance(error, dict):
        msg = error.get("message") or error.get("error_user_msg")
        code = error.get("code")
        if msg:
            return f"{msg} (code={code})" if code is not None else str(msg)
    return str(data)[:500]


async def exchange_code(code: str) -> str:
    """Troca o `code` do Embedded Signup pelo access token de longa duração.

    Returns:
        access_token (str)
    """
    settings = get_settings()
    url = f"{settings.graph_api_base}/oauth/access_token"
    params = {
        "client_id": settings.META_APP_ID,
        "client_secret": settings.META_APP_SECRET,
        "code": code,
    }
    async with httpx.AsyncClient(timeout=_HTTP_TIMEOUT_SECONDS) as client:
        try:
            response = await client.get(url, params=params)
        except httpx.HTTPError as exc:
            raise UpstreamException(
                f"Falha ao trocar code com a Meta: {exc}"
            ) from exc

    if response.is_error:
        raise UpstreamException(
            f"Meta /oauth/access_token retornou {response.status_code}: "
            f"{_extract_error_detail(response)}"
        )

    data = response.json()
    token = data.get("access_token")
    if not token:
        raise UpstreamException("Resposta da Meta sem access_token")
    return str(token)


async def get_phone_number_details(
    phone_number_id: str, access_token: str
) -> dict[str, Any]:
    """Busca detalhes do número (`display_phone_number`, `verified_name`)."""
    settings = get_settings()
    url = f"{settings.graph_api_base}/{phone_number_id}"
    params = {"fields": "display_phone_number,verified_name"}
    headers = {"Authorization": f"Bearer {access_token}"}

    async with httpx.AsyncClient(timeout=_HTTP_TIMEOUT_SECONDS) as client:
        try:
            response = await client.get(url, params=params, headers=headers)
        except httpx.HTTPError as exc:
            raise UpstreamException(
                f"Falha ao buscar detalhes do número na Meta: {exc}"
            ) from exc

    if response.is_error:
        raise UpstreamException(
            f"Meta GET /{phone_number_id} retornou {response.status_code}: "
            f"{_extract_error_detail(response)}"
        )

    data = response.json()
    return {
        "display_phone_number": data.get("display_phone_number"),
        "verified_name": data.get("verified_name"),
    }


async def subscribe_app_to_waba(waba_id: str, access_token: str) -> None:
    """Assina o app no webhook do WABA do cliente."""
    settings = get_settings()
    url = f"{settings.graph_api_base}/{waba_id}/subscribed_apps"
    headers = {"Authorization": f"Bearer {access_token}"}

    async with httpx.AsyncClient(timeout=_HTTP_TIMEOUT_SECONDS) as client:
        try:
            response = await client.post(url, headers=headers)
        except httpx.HTTPError as exc:
            raise UpstreamException(
                f"Falha ao assinar webhook do WABA: {exc}"
            ) from exc

    if response.is_error:
        raise UpstreamException(
            f"Meta POST /{waba_id}/subscribed_apps retornou {response.status_code}: "
            f"{_extract_error_detail(response)}"
        )


async def register_phone_number(
    phone_number_id: str, access_token: str
) -> dict[str, Any]:
    """Registra o número no Cloud API.

    Não bloqueia em caso de erro: devolve `{"registered": False, "error": ...}`
    porque o número pode já estar registrado, ou o cliente pode ter 2FA
    configurado (pin não funciona). O fluxo continua mesmo se isso falhar.
    """
    settings = get_settings()
    url = f"{settings.graph_api_base}/{phone_number_id}/register"
    headers = {"Authorization": f"Bearer {access_token}"}
    body = {"messaging_product": "whatsapp", "pin": settings.META_REGISTER_PIN}

    async with httpx.AsyncClient(timeout=_HTTP_TIMEOUT_SECONDS) as client:
        try:
            response = await client.post(url, headers=headers, json=body)
        except httpx.HTTPError as exc:
            return {"registered": False, "error": f"network: {exc}"}

    if response.is_error:
        return {
            "registered": False,
            "error": _extract_error_detail(response),
            "status_code": response.status_code,
        }
    return {"registered": True}
