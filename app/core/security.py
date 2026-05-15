"""Validação de JWT do Supabase.

O frontend autentica via Supabase Auth e envia o `access_token` no header
`Authorization: Bearer <jwt>`. Aqui validamos a assinatura usando o
`SUPABASE_JWT_SECRET` (HS256) e retornamos o `user_id` (sub do token).
"""

from __future__ import annotations

import jwt
from fastapi import Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedException

security_scheme = HTTPBearer(
    scheme_name="Supabase JWT",
    description="Access token do Supabase Auth (sessão do usuário).",
)


def _decode_supabase_jwt(token: str) -> dict:
    """Decodifica e valida o JWT do Supabase. Lança UnauthorizedException."""
    settings = get_settings()
    try:
        return jwt.decode(
            token,
            settings.SUPABASE_JWT_SECRET,
            algorithms=["HS256"],
            audience="authenticated",
            options={"require": ["sub", "exp"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedException("Sessão expirada") from exc
    except jwt.InvalidAudienceError as exc:
        raise UnauthorizedException("Audience do token inválido") from exc
    except jwt.InvalidTokenError as exc:
        raise UnauthorizedException("Token inválido") from exc


async def get_current_user_id(
    credentials: HTTPAuthorizationCredentials = Security(security_scheme),
) -> str:
    """Retorna o `user_id` (auth.uid) do JWT do Supabase."""
    token = credentials.credentials
    if not token:
        raise UnauthorizedException("Token não fornecido")

    payload = _decode_supabase_jwt(token)
    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedException("Token sem sub")
    return str(user_id)
