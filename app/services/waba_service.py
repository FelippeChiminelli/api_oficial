"""Camada de persistência das conexões WABA no Supabase.

Encapsula leitura/escrita na tabela `waba_config`. Toda escrita usa a
service role (bypassa RLS) — o controle de tenant é feito antes pela
camada de roteador, validando que o `empresa_id` corresponde ao usuário
autenticado.
"""

from __future__ import annotations

from typing import Any

from app.core.exceptions import NotFoundException
from app.utils.supabase_client import get_supabase

_TABLE = "waba_config"


def _row_to_dict(row: dict[str, Any]) -> dict[str, Any]:
    """Normaliza a linha do banco para o shape esperado pelo Pydantic."""
    return {
        "id": row["id"],
        "empresa_id": row["empresa_id"],
        "waba_id": row["waba_id"],
        "phone_number_id": row["phone_number_id"],
        "display_phone_number": row.get("display_phone_number"),
        "verified_name": row.get("verified_name"),
        "status": row["status"],
        "connected_at": row["connected_at"],
        "updated_at": row["updated_at"],
    }


async def upsert_connection(
    *,
    empresa_id: str,
    waba_id: str,
    phone_number_id: str,
    display_phone_number: str | None,
    verified_name: str | None,
    access_token: str,
) -> dict[str, Any]:
    """Cria/atualiza uma conexão WABA usando `phone_number_id` como conflito.

    Se o número já existir (mesmo `phone_number_id`), reativa setando
    `status='active'` e atualiza tokens/nome.
    """
    supabase = get_supabase()
    payload = {
        "empresa_id": empresa_id,
        "waba_id": waba_id,
        "phone_number_id": phone_number_id,
        "display_phone_number": display_phone_number,
        "verified_name": verified_name,
        "access_token": access_token,
        "status": "active",
    }
    result = (
        supabase.table(_TABLE)
        .upsert(payload, on_conflict="phone_number_id")
        .execute()
    )
    if not result.data:
        # Alguns drivers do supabase-py podem não retornar `data` no upsert;
        # caímos para um SELECT por phone_number_id (único).
        fetched = (
            supabase.table(_TABLE)
            .select("*")
            .eq("phone_number_id", phone_number_id)
            .limit(1)
            .execute()
        )
        if not fetched.data:
            raise NotFoundException("Falha ao persistir a conexão WABA")
        return _row_to_dict(fetched.data[0])
    return _row_to_dict(result.data[0])


async def list_by_empresa(empresa_id: str) -> list[dict[str, Any]]:
    """Lista conexões WABA da empresa (todas as status)."""
    supabase = get_supabase()
    result = (
        supabase.table(_TABLE)
        .select(
            "id, empresa_id, waba_id, phone_number_id, display_phone_number, "
            "verified_name, status, connected_at, updated_at"
        )
        .eq("empresa_id", empresa_id)
        .order("connected_at", desc=True)
        .execute()
    )
    return [_row_to_dict(row) for row in (result.data or [])]


async def disconnect(
    *, empresa_id: str, phone_number_id: str
) -> dict[str, Any]:
    """Marca a conexão como `disconnected` sem deletar a linha.

    Valida que o `phone_number_id` pertence à empresa do usuário (defesa
    em profundidade, mesmo com a checagem do router).
    """
    supabase = get_supabase()
    found = (
        supabase.table(_TABLE)
        .select("id, empresa_id")
        .eq("phone_number_id", phone_number_id)
        .limit(1)
        .execute()
    )
    if not found.data:
        raise NotFoundException("Conexão WABA não encontrada")

    row = found.data[0]
    if row["empresa_id"] != empresa_id:
        raise NotFoundException("Conexão WABA não encontrada")

    supabase.table(_TABLE).update({"status": "disconnected"}).eq(
        "id", row["id"]
    ).execute()
    return {"status": "disconnected", "phone_number_id": phone_number_id}
