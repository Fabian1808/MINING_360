from fastapi.testclient import TestClient

API = "/api/v1"


def test_health_reports_ok(client: TestClient):
    response = client.get(f"{API}/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["environment"] == "test"


def test_root_points_to_docs_and_health(client: TestClient):
    body = client.get("/").json()
    assert body["name"] == "MINING 360 API"
    assert body["docs"] == "/docs"
    assert body["health"] == f"{API}/health"


def test_login_returns_token_and_role(client: TestClient):
    response = client.post(
        f"{API}/auth/login",
        json={"email": "  Ejecutivo@Mining360.Demo ", "password": "Mining360!Exec"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in_minutes"] == 480
    assert body["access_token"]
    assert body["user"]["email"] == "ejecutivo@mining360.demo"
    assert body["user"]["role"] == "ejecutivo"
    assert body["user"]["role_label"] == "Dirección Ejecutiva"
    assert "password" not in body["user"]


def test_all_demo_users_can_login(client: TestClient):
    accounts = [
        ("admin@mining360.demo", "Mining360!Admin", "admin"),
        ("ejecutivo@mining360.demo", "Mining360!Exec", "ejecutivo"),
        ("operaciones@mining360.demo", "Mining360!Ops", "operaciones"),
        ("analista@mining360.demo", "Mining360!Analyst", "analista"),
    ]
    for email, password, role in accounts:
        response = client.post(f"{API}/auth/login", json={"email": email, "password": password})
        assert response.status_code == 200, email
        assert response.json()["user"]["role"] == role


def test_login_rejects_wrong_password(client: TestClient):
    response = client.post(
        f"{API}/auth/login",
        json={"email": "admin@mining360.demo", "password": "clave-incorrecta"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Credenciales inválidas."


def test_login_rejects_unknown_email(client: TestClient):
    response = client.post(
        f"{API}/auth/login",
        json={"email": "nadie@mining360.demo", "password": "Mining360!Admin"},
    )
    assert response.status_code == 401


def test_login_validation_error_for_short_password(client: TestClient):
    response = client.post(
        f"{API}/auth/login",
        json={"email": "admin@mining360.demo", "password": "123"},
    )
    assert response.status_code == 422


def test_me_requires_bearer_token(client: TestClient):
    response = client.get(f"{API}/auth/me")
    assert response.status_code == 401


def test_me_rejects_invalid_token(client: TestClient):
    response = client.get(f"{API}/auth/me", headers={"Authorization": "Bearer token-falso"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Sesión no válida o expirada."


def test_me_returns_authenticated_user(client: TestClient, auth_headers: dict[str, str]):
    response = client.get(f"{API}/auth/me", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "admin@mining360.demo"
    assert body["role"] == "admin"


def test_protected_endpoints_require_authentication(client: TestClient):
    protected = [
        f"{API}/auth/me",
        f"{API}/executive/overview",
        f"{API}/areas",
        f"{API}/areas/PLA-PRO",
        f"{API}/digital-twin/scene",
        f"{API}/digital-twin/installations/INST-PLANTA-01",
        f"{API}/processes/value-chain",
        f"{API}/governance/overview",
        f"{API}/search?q=planta",
    ]
    for path in protected:
        assert client.get(path).status_code == 401, path
