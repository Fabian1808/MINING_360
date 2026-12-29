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
        f"{API}/organization/org-chart",
        f"{API}/organization/employees",
        f"{API}/operations/overview",
        f"{API}/operations/series",
        f"{API}/digital-twin/scene",
        f"{API}/digital-twin/installations/INST-PLANTA-01",
        f"{API}/processes/value-chain",
        f"{API}/governance/overview",
        f"{API}/gerencias",
        f"{API}/gerencias/GER-OPS",
        f"{API}/search?q=planta",
    ]
    for path in protected:
        assert client.get(path).status_code == 401, path


def _headers_for(client: TestClient, email: str, password: str) -> dict[str, str]:
    response = client.post(f"{API}/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


ALL_PERMISSIONS = [
    "executive:read",
    "areas:read",
    "organization:read",
    "operations:read",
    "digital_twin:read",
    "processes:read",
    "governance:read",
    "search:read",
    "gerencias:read",
    "etl:manage",
    "scenarios:read",
    "scenarios:write",
    "scenarios:approve",
    "management:read",
    "management:propose",
    "management:approve",
    "audit:read",
    "users:manage",
]

OPERATIONS_PERMISSIONS = [
    "areas:read",
    "organization:read",
    "operations:read",
    "digital_twin:read",
    "processes:read",
    "search:read",
    "scenarios:read",
    "management:read",
    "management:propose",
]


def test_login_and_me_expose_role_permissions(client: TestClient, auth_headers: dict[str, str]):
    admin_login = client.post(
        f"{API}/auth/login",
        json={"email": "admin@mining360.demo", "password": "Mining360!Admin"},
    ).json()
    assert admin_login["user"]["permissions"] == ALL_PERMISSIONS
    me = client.get(f"{API}/auth/me", headers=auth_headers).json()
    assert me["permissions"] == ALL_PERMISSIONS

    ops_login = client.post(
        f"{API}/auth/login",
        json={"email": "operaciones@mining360.demo", "password": "Mining360!Ops"},
    ).json()
    assert ops_login["user"]["role"] == "operaciones"
    assert ops_login["user"]["permissions"] == OPERATIONS_PERMISSIONS


def test_operaciones_cannot_access_executive_or_governance(client: TestClient):
    headers = _headers_for(client, "operaciones@mining360.demo", "Mining360!Ops")
    for path in (
        f"{API}/executive/overview",
        f"{API}/governance/overview",
        f"{API}/gerencias",
        f"{API}/gerencias/GER-OPS",
    ):
        response = client.get(path, headers=headers)
        assert response.status_code == 403, path
        assert response.json()["detail"] == "No tienes permisos para acceder a esta sección."


def test_operaciones_can_access_operational_modules(client: TestClient):
    headers = _headers_for(client, "operaciones@mining360.demo", "Mining360!Ops")
    allowed = [
        f"{API}/auth/me",
        f"{API}/areas",
        f"{API}/areas/PLA-PRO",
        f"{API}/organization/org-chart",
        f"{API}/organization/employees",
        f"{API}/operations/overview",
        f"{API}/operations/series",
        f"{API}/digital-twin/scene",
        f"{API}/digital-twin/installations/INST-PLANTA-01",
        f"{API}/processes/value-chain",
        f"{API}/search?q=planta",
    ]
    for path in allowed:
        assert client.get(path, headers=headers).status_code == 200, path


def test_admin_ejecutivo_and_analista_can_access_all_modules(client: TestClient):
    accounts = [
        ("admin@mining360.demo", "Mining360!Admin"),
        ("ejecutivo@mining360.demo", "Mining360!Exec"),
        ("analista@mining360.demo", "Mining360!Analyst"),
    ]
    modules = [
        f"{API}/executive/overview",
        f"{API}/areas",
        f"{API}/areas/PLA-PRO",
        f"{API}/organization/org-chart",
        f"{API}/organization/employees",
        f"{API}/operations/overview",
        f"{API}/operations/series",
        f"{API}/digital-twin/scene",
        f"{API}/digital-twin/installations/INST-PLANTA-01",
        f"{API}/processes/value-chain",
        f"{API}/governance/overview",
        f"{API}/gerencias",
        f"{API}/gerencias/GER-OPS",
        f"{API}/search?q=planta",
    ]
    for email, password in accounts:
        headers = _headers_for(client, email, password)
        perms = client.get(f"{API}/auth/me", headers=headers).json()["permissions"]
        for required in (
            "executive:read",
            "areas:read",
            "organization:read",
            "operations:read",
            "digital_twin:read",
            "processes:read",
            "governance:read",
            "search:read",
            "gerencias:read",
        ):
            assert required in perms, (email, required)
        for path in modules:
            assert client.get(path, headers=headers).status_code == 200, (email, path)


def test_role_change_applies_without_issuing_new_token(client: TestClient):
    from app.models import User, UserRole

    from app.db.session import SessionLocal

    headers = _headers_for(client, "operaciones@mining360.demo", "Mining360!Ops")
    assert client.get(f"{API}/governance/overview", headers=headers).status_code == 403

    with SessionLocal() as db:
        user = db.query(User).filter(User.email == "operaciones@mining360.demo").one()
        original_role = user.role
        user.role = UserRole.ANALISTA
        db.commit()
    try:
        assert client.get(f"{API}/governance/overview", headers=headers).status_code == 200
        assert client.get(f"{API}/auth/me", headers=headers).json()["role"] == "analista"
    finally:
        with SessionLocal() as db:
            user = db.query(User).filter(User.email == "operaciones@mining360.demo").one()
            user.role = original_role
            db.commit()


def test_ensure_admin_user_bootstraps_idempotent_admin():
    from sqlalchemy import select

    from app.core.config import get_settings
    from app.core.security import verify_password
    from app.db.session import SessionLocal
    from app.models import AuditEvent, User, UserRole
    from app.seed.run import ensure_admin_user

    settings = get_settings()
    email = "bootstrap-admin@mining360.test"
    password = "ClaveBootstrapSegura#2026"
    previous = (settings.admin_email, settings.admin_password, settings.admin_full_name)
    settings.admin_email = email
    settings.admin_password = password
    settings.admin_full_name = "Admin Bootstrap"
    try:
        with SessionLocal() as db:
            assert ensure_admin_user(db) is True
            user = db.scalar(select(User).where(User.email == email))
            assert user is not None
            assert user.role == UserRole.ADMIN
            assert user.is_active is True
            assert user.full_name == "Admin Bootstrap"
            assert verify_password(password, user.password_hash)
            event = db.scalar(
                select(AuditEvent).where(
                    AuditEvent.actor_id == user.id,
                    AuditEvent.action == "bootstrap.admin_created",
                )
            )
            assert event is not None

            # Segunda ejecución: idempotente, no duplica ni modifica al usuario existente.
            assert ensure_admin_user(db) is False
    finally:
        settings.admin_email, settings.admin_password, settings.admin_full_name = previous
        with SessionLocal() as db:
            leftover = db.scalar(select(User).where(User.email == email))
            if leftover is not None:
                for audit in db.scalars(
                    select(AuditEvent).where(AuditEvent.actor_id == leftover.id)
                ).all():
                    db.delete(audit)
                db.delete(leftover)
                db.commit()
