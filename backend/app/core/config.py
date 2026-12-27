from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEV_DEFAULT_SECRET = "dev-secret-solo-para-desarrollo-local-cambiar-en-produccion"


class Settings(BaseSettings):
    """Configuración central de MINING 360 API."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "MINING 360 API"
    app_version: str = "0.2.0"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"

    database_url: str = "postgresql+psycopg://mining360:mining360_dev@localhost:5432/mining360"
    jwt_secret: str = _DEV_DEFAULT_SECRET
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480
    jwt_refresh_expire_minutes: int = 60 * 24 * 7
    cookie_secure: bool = False

    # Redis opcional para rate limiting y revocación JWT compartidos entre réplicas.
    redis_url: str | None = None

    # Rate limiting por minuto (IP + bucket). En entorno `test` se desactiva para no frenar suites.
    rate_limit_auth_per_minute: int = 20
    rate_limit_api_per_minute: int = 240

    # Fecha de corte de los datos sintéticos de demostración (no es la fecha del sistema).
    demo_as_of: str = "2026-12-27"

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @model_validator(mode="after")
    def validate_production_secret(self) -> "Settings":
        if self.environment.lower() == "production":
            if self.jwt_secret == _DEV_DEFAULT_SECRET or len(self.jwt_secret) < 32:
                raise ValueError(
                    "JWT_SECRET inseguro para entorno production: define un secreto aleatorio de al menos 32 caracteres."
                )
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
