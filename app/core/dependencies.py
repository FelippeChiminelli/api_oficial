"""Dependências FastAPI compartilhadas.

`CurrentUserId` -> uuid do usuário autenticado (sub do JWT).
`CurrentEmpresaId` -> uuid da empresa associada ao perfil do usuário,
resolvido em `profiles.empresa_id`.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends

from app.core.exceptions import ForbiddenException
from app.core.security import get_current_user_id
from app.utils.supabase_client import get_supabase


CurrentUserId = Annotated[str, Depends(get_current_user_id)]


async def get_current_empresa_id(user_id: CurrentUserId) -> str:
    """Resolve o `empresa_id` do usuário autenticado via tabela `profiles`."""
    supabase = get_supabase()
    result = (
        supabase.table("profiles")
        .select("empresa_id")
        .eq("uuid", user_id)
        .limit(1)
        .execute()
    )
    if not result.data:
        raise ForbiddenException("Perfil não encontrado para o usuário")

    empresa_id = result.data[0].get("empresa_id")
    if not empresa_id:
        raise ForbiddenException("Usuário sem empresa vinculada")
    return str(empresa_id)


CurrentEmpresaId = Annotated[str, Depends(get_current_empresa_id)]
