from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    # Neon (plan gratuito) suspende el compute tras 5 min de inactividad y cierra conexiones
    # ociosas; reciclar el pool evita reutilizar sockets muertos.
    pool_recycle=300,
    future=True,
    # psycopg 3 desactiva las sentencias preparadas: es compatible con el pooler de Neon
    # (PgBouncer en modo transacción) y no cambia el comportamiento contra PostgreSQL directo.
    connect_args={"prepare_threshold": None},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_schemas_and_extensions() -> None:
    """Crea extensiones y esquemas. Usado en pruebas y arranque local; en producción manda Alembic."""
    from app.db.base import SCHEMAS

    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
        for schema in SCHEMAS:
            conn.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{schema}"'))
