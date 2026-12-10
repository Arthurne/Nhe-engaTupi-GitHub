"""Configurações da aplicação carregadas exclusivamente por variáveis de ambiente."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Configurações tipadas e validadas da aplicação Nhe'engaTupi."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Nhe'engaTupi"
    app_env: str = Field(default="development", pattern="^(development|test|production)$")
    debug: bool = False

    secret_key: str = Field(
        default="dev-insecure-change-me-at-least-32-bytes-long",
        min_length=32,
    )
    database_url: str = "postgresql+psycopg://nheengatupi:postgres@localhost:5432/nheengatupi"

    session_cookie_name: str = "nheengatupi_session"
    csrf_cookie_name: str = "nheengatupi_csrf"
    session_ttl_hours: int = Field(default=168, ge=1, le=720)
    session_cookie_secure: bool = False

    demo_mode_banner: bool = True
    enable_demo_content: bool = False

    templates_dir: Path = BASE_DIR / "templates"
    static_dir: Path = BASE_DIR / "static"
    audio_storage_dir: Path = BASE_DIR.parent.parent / "media" / "audio"

    @field_validator("database_url")
    @classmethod
    def reject_sqlite_outside_tests(cls, value: str, info) -> str:
        """Impede o uso de SQLite fora do ambiente de testes isolados."""
        app_env = info.data.get("app_env", "development")
        if app_env != "test" and value.strip().lower().startswith("sqlite"):
            raise ValueError(
                "SQLite é proibido fora do ambiente de testes. "
                "Configure PostgreSQL em DATABASE_URL."
            )
        return value

    @field_validator("secret_key")
    @classmethod
    def require_strong_secret_in_production(cls, value: str, info) -> str:
        """Garante que a chave padrão ou fraca não seja usada em produção."""
        app_env = info.data.get("app_env", "development")
        if app_env == "production" and ("change-me" in value or len(set(value)) < 8):
            raise ValueError("Defina um SECRET_KEY seguro antes de executar em produção.")
        return value

    @field_validator("debug")
    @classmethod
    def forbid_debug_in_production(cls, value: bool, info) -> bool:
        """Impede modo debug ativo em produção (exposição de OpenAPI/diagnósticos)."""
        app_env = info.data.get("app_env", "development")
        if app_env == "production" and value:
            raise ValueError("DEBUG não pode estar habilitado em produção.")
        return value


@lru_cache
def get_settings() -> Settings:
    """Retorna instância em cache das configurações da aplicação."""
    return Settings()
