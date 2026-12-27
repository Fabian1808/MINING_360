"""Configuración de pruebas de MINING 360.

Las pruebas corren contra una base PostgreSQL/PostGIS dedicada (`mining360_test`) que se
recrea desde cero en cada sesión aplicando las migraciones Alembic reales y la semilla.
Nunca se usa la base de desarrollo ni datos externos.
"""

from __future__ import annotations

import os
from pathlib import Path

import psycopg
from sqlalchemy.engine import make_url

BACKEND_DIR = Path(__file__).resolve().parents[1]

# URL base: la del entorno (Docker/CI) o la de desarrollo local.
_BASE_DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+psycopg://mining360:mining360_dev@localhost:5432/mining360"
)
_TEST_DB_NAME = os.environ.get("TEST_DB_NAME", "mining360_test")
_base = make_url(_BASE_DATABASE_URL)
_TEST_URL = _base.set(database=_TEST_DB_NAME)

# Debe fijarse ANTES de importar la app: Settings y el engine se crean al importar.
os.environ["DATABASE_URL"] = _TEST_URL.render_as_string(hide_password=False)
os.environ["JWT_SECRET"] = "test-secret-mining360-solo-para-pruebas-automatizadas-32"
os.environ["DEMO_AS_OF"] = "2026-12-27"
os.environ["ENVIRONMENT"] = "test"

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db.session import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.seed.run import seed_all  # noqa: E402

API = "/api/v1"


def _recreate_test_database() -> None:
    admin_url = _base.set(drivername="postgresql", database="postgres")
    with psycopg.connect(admin_url.render_as_string(hide_password=False), autocommit=True) as conn:
        conn.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
            "WHERE datname = %s AND pid <> pg_backend_pid()",
            (_TEST_DB_NAME,),
        )
        conn.execute(f'DROP DATABASE IF EXISTS "{_TEST_DB_NAME}"')
        conn.execute(f'CREATE DATABASE "{_TEST_DB_NAME}"')


@pytest.fixture(scope="session", autouse=True)
def prepared_database():
    _recreate_test_database()

    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    command.upgrade(alembic_cfg, "head")

    with SessionLocal() as db:
        assert seed_all(db) is True

    yield


@pytest.fixture(scope="session")
def client(prepared_database) -> TestClient:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def admin_token(client: TestClient) -> str:
    response = client.post(
        f"{API}/auth/login",
        json={"email": "admin@mining360.demo", "password": "Mining360!Admin"},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture(scope="session")
def auth_headers(admin_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture()
def executive_headers(client: TestClient) -> dict[str, str]:
    response = client.post(
        f"{API}/auth/login",
        json={"email": "ejecutivo@mining360.demo", "password": "Mining360!Exec"},
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}
