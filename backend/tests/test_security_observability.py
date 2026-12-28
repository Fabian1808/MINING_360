import pytest
from fastapi.testclient import TestClient

from app.core.config import _DEV_DEFAULT_SECRET, Settings
from app.core.rate_limit import SlidingWindowRateLimiter
from app.core.security import create_refresh_token

API = "/api/v1"


def test_metrics_and_security_headers(client: TestClient):
    res = client.get(f"{API}/health")
    assert res.status_code == 200
    assert res.headers.get("X-Request-ID")
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"

    metrics = client.get("/metrics")
    assert metrics.status_code == 200
    assert "mining360_http_requests_total" in metrics.text
    assert "text/plain" in metrics.headers.get("content-type", "")


def test_refresh_rotation_and_logout_revocation(client: TestClient):
    login = client.post(
        f"{API}/auth/login",
        json={"email": "analista@mining360.demo", "password": "Mining360!Analyst"},
    )
    assert login.status_code == 200
    assert login.headers.get("Cache-Control") == "no-store"
    old_access = login.json()["access_token"]
    old_refresh = login.cookies.get("mining360_refresh")
    assert old_refresh

    # Refresh token cannot be used as Bearer access token
    assert client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {old_refresh}"}).status_code == 401

    # Rotate refresh token
    rotated = client.post(f"{API}/auth/refresh", json={"refresh_token": old_refresh})
    assert rotated.status_code == 200
    new_access = rotated.json()["access_token"]

    # Reusing rotated refresh token fails
    reused = client.post(f"{API}/auth/refresh", json={"refresh_token": old_refresh})
    assert reused.status_code == 401

    # Logout revokes current access token
    out = client.post(f"{API}/auth/logout", headers={"Authorization": f"Bearer {new_access}"})
    assert out.status_code == 200
    assert client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {new_access}"}).status_code == 401
    # Old access issued before logout still works unless revoked; sanity check decode format
    assert old_access != new_access


def test_production_rejects_default_jwt_secret():
    with pytest.raises(ValueError, match="JWT_SECRET inseguro"):
        Settings(environment="production", jwt_secret=_DEV_DEFAULT_SECRET)
    with pytest.raises(ValueError, match="JWT_SECRET inseguro"):
        Settings(environment="production", jwt_secret="too-short")
    with pytest.raises(ValueError, match="JWT_SECRET inseguro"):
        Settings(
            environment="production",
            jwt_secret="REEMPLAZAR_CON_SECRETO_ALEATORIO_MINIMO_32_CARACTERES",
        )
    with pytest.raises(ValueError, match="ADMIN_PASSWORD inseguro"):
        Settings(environment="production", jwt_secret="x" * 40, admin_password="corta")
    with pytest.raises(ValueError, match="ADMIN_PASSWORD inseguro"):
        Settings(
            environment="production",
            jwt_secret="x" * 40,
            admin_password="REEMPLAZAR_PASSWORD_ADMIN_FUERTE",
        )
    # Un admin definido solo por entorno es válido si la contraseña es fuerte.
    ok = Settings(
        environment="production",
        jwt_secret="x" * 40,
        admin_email="admin@empresa.com",
        admin_password="ClaveAdminMuyFuerte#2026",
    )
    assert ok.seed_demo_users is True


def test_rate_limiter_sliding_window():
    limiter = SlidingWindowRateLimiter()
    assert limiter.allow("k", limit=2, window_seconds=60.0)[0] is True
    assert limiter.allow("k", limit=2, window_seconds=60.0)[0] is True
    allowed, retry_after = limiter.allow("k", limit=2, window_seconds=60.0)
    assert allowed is False
    assert retry_after >= 1


def test_refresh_token_cannot_bypass_access_type(client: TestClient):
    token = create_refresh_token("00000000-0000-0000-0000-000000000001")
    res = client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401


def test_health_reports_redis_status(client: TestClient):
    res = client.get(f"{API}/health")
    assert res.status_code == 200
    assert res.json()["redis"] in {"ok", "disabled", "unavailable"}
