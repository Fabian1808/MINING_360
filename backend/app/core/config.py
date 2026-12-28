from functools import lru_cache

from pydantic import field_validator, model_validator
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

    # Semilla: los datos de referencia (áreas, KPIs, instalaciones, fuentes) se cargan siempre;
    # las cuentas demo con contraseñas públicas solo si `SEED_DEMO_USERS=1` (por defecto en dev).
    # En producción se recomienda `SEED_DEMO_USERS=0` y crear el admin desde las variables ADMIN_*.
    seed_demo_users: bool = True
    admin_email: str | None = None
    admin_password: str | None = None
    admin_full_name: str = "Administrador MINING 360"

    # Directorio con la SPA compilada (imagen todo-en-uno para Render/Neon). Vacío = solo API.
    static_dir: str | None = None

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: object) -> object:
        """Acepta la URL tal como la entrega Neon (`postgresql://...`) y usa el driver psycopg 3."""
        if isinstance(value, str):
            if value.startswith("postgres://"):
                return "postgresql+psycopg://" + value[len("postgres://") :]
            if value.startswith("postgresql://"):
                return "postgresql+psycopg://" + value[len("postgresql://") :]
        return value

    @model_validator(mode="after")
    def validate_production_secret(self) -> "Settings":
        if self.environment.lower() == "production":
            if (
                self.jwt_secret == _DEV_DEFAULT_SECRET
                or len(self.jwt_secret) < 32
                or "REEMPLAZAR" in self.jwt_secret.upper()
            ):
                raise ValueError(
                    "JWT_SECRET inseguro para entorno production: define un secreto aleatorio de al menos 32 caracteres."
                )
        password = self.admin_password or ""
        if password and (len(password) < 12 or "REEMPLAZAR" in password.upper()):
            raise ValueError(
                "ADMIN_PASSWORD inseguro: debe tener al menos 12 caracteres y no ser el valor de ejemplo."
            )
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
