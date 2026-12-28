"""Pruebas del despliegue gratuito (Render + Neon): URL de Neon y SPA servida por FastAPI."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import mount_spa

CSP_HEADER = "Content-Security-Policy"


def test_database_url_normalizes_postgres_schemes():
    from_neon = Settings(database_url="postgresql://user:pass@ep-demo.neon.tech/neondb?sslmode=require")
    assert from_neon.database_url == (
        "postgresql+psycopg://user:pass@ep-demo.neon.tech/neondb?sslmode=require"
    )

    legacy = Settings(database_url="postgres://user:pass@localhost:5432/mining360")
    assert legacy.database_url == "postgresql+psycopg://user:pass@localhost:5432/mining360"

    explicit = Settings(database_url="postgresql+psycopg://user:pass@localhost:5432/mining360")
    assert explicit.database_url == "postgresql+psycopg://user:pass@localhost:5432/mining360"


def _write_dist(static_dir: Path) -> None:
    assets = static_dir / "assets"
    assets.mkdir(parents=True)
    (static_dir / "index.html").write_text(
        "<!doctype html><html><head><title>MINING 360</title></head>"
        '<body><div id="root">MINING 360 SPA</div>'
        '<script type="module" src="/assets/app-abc123.js"></script></body></html>',
        encoding="utf-8",
    )
    (assets / "app-abc123.js").write_text("console.log('mining360');\n", encoding="utf-8")
    (static_dir / "favicon.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'/>", encoding="utf-8")


def test_mount_spa_serves_frontend_and_preserves_api(tmp_path: Path):
    static_dir = tmp_path / "dist"
    _write_dist(static_dir)

    app = FastAPI()

    @app.get("/api/v1/ping")
    def ping() -> dict:
        return {"ok": True}

    index = mount_spa(app, str(static_dir))
    assert index == (static_dir / "index.html").resolve()

    with TestClient(app) as client:
        api = client.get("/api/v1/ping")
        assert api.status_code == 200
        assert api.json() == {"ok": True}

        root = client.get("/")
        assert root.status_code == 200
        assert "MINING 360 SPA" in root.text
        assert "default-src 'self'" in root.headers[CSP_HEADER]
        assert root.headers["Cache-Control"] == "no-cache"

        deep_link = client.get("/areas/PLA-PRO")
        assert deep_link.status_code == 200
        assert "MINING 360 SPA" in deep_link.text

        asset = client.get("/assets/app-abc123.js")
        assert asset.status_code == 200
        assert "console.log" in asset.text
        assert "immutable" in asset.headers["Cache-Control"]

        favicon = client.get("/favicon.svg")
        assert favicon.status_code == 200

        missing_asset = client.get("/assets/no-existe.js")
        assert missing_asset.status_code == 404

        unknown_api = client.get("/api/v1/no-existe")
        assert unknown_api.status_code == 404
        assert unknown_api.json() == {"detail": "Recurso no encontrado."}


def test_mount_spa_does_not_leak_files_outside_static_root(tmp_path: Path):
    static_dir = tmp_path / "dist"
    _write_dist(static_dir)
    (tmp_path / "secreto.txt").write_text("NO-DEBE-SALIR", encoding="utf-8")

    app = FastAPI()
    mount_spa(app, str(static_dir))
    with TestClient(app) as client:
        response = client.get("/..%2fsecreto.txt")
        assert response.status_code == 200
        assert "NO-DEBE-SALIR" not in response.text
        assert "MINING 360 SPA" in response.text


def test_mount_spa_is_noop_without_built_frontend(tmp_path: Path):
    app = FastAPI()
    assert mount_spa(app, None) is None
    assert mount_spa(app, str(tmp_path / "no-existe")) is None
