from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.routers.v1 import whatsapp

settings = get_settings()

DESCRIPTION = """
## ADV-CRM WhatsApp Cloud API

Serviço interno responsável pela integração com a **Meta Cloud API**
(WhatsApp Business Platform) via Embedded Signup.

Consumido pelo frontend do CRM autenticado por **JWT do Supabase**.
"""

# Em produção desabilitamos as docs públicas; em development liberamos.
_docs_url = "/docs" if settings.is_dev else None
_redoc_url = "/redoc" if settings.is_dev else None
_openapi_url = "/openapi.json" if settings.is_dev else None

app = FastAPI(
    title=settings.API_TITLE,
    description=DESCRIPTION,
    version=settings.API_VERSION,
    docs_url=_docs_url,
    redoc_url=_redoc_url,
    openapi_url=_openapi_url,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(whatsapp.router, prefix="/api/v1", tags=["WhatsApp Cloud API"])


@app.get("/", include_in_schema=False)
async def root():
    """Endpoint raiz informativo (serviço interno, sem docs públicas)."""
    return {
        "service": "api_whatsapp",
        "status": "running",
        "version": settings.API_VERSION,
        "health": "/health",
        "docs": "/docs (apenas quando API_ENV=development)",
    }


@app.get("/health", tags=["Sistema"])
async def health_check():
    """Verifica se o serviço está funcionando."""
    return {"status": "ok", "version": settings.API_VERSION}
