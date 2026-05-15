from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Configurações do serviço api_whatsapp carregadas de variáveis de ambiente."""

    # Meta Cloud API
    META_APP_ID: str
    META_APP_SECRET: str
    META_GRAPH_VERSION: str = "v22.0"
    META_REGISTER_PIN: str = "000000"

    # Supabase
    SUPABASE_URL: str
    SUPABASE_SERVICE_ROLE_KEY: str
    SUPABASE_JWT_SECRET: str

    # API
    API_ENV: str = "production"
    API_TITLE: str = "ADV-CRM WhatsApp Cloud API"
    API_VERSION: str = "1.0.0"

    # CORS
    ALLOWED_ORIGINS: str = "*"

    @property
    def cors_origins(self) -> list[str]:
        if self.ALLOWED_ORIGINS == "*":
            return ["*"]
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",")]

    @property
    def is_dev(self) -> bool:
        return self.API_ENV == "development"

    @property
    def graph_api_base(self) -> str:
        return f"https://graph.facebook.com/{self.META_GRAPH_VERSION}"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
    }


@lru_cache()
def get_settings() -> Settings:
    # Falso positivo do basedpyright: pydantic-settings carrega campos
    # obrigatórios do .env/ambiente.
    return Settings()  # pyright: ignore[reportCallIssue]
