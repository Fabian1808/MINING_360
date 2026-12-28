"""Pruebas de gestión de usuarios y contraseñas (P0-4)."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import or_, select

API = "/api/v1"


def _headers_for(client: TestClient, email: str, password: str) -> dict[str, str]:
    response = client.post(f"{API}/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _cleanup_users(emails: list[str]) -> None:
    """Elimina usuarios temporales y su auditoría para no contaminar el resto de pruebas."""
    from app.db.session import SessionLocal
    from app.models import AuditEvent, User

    with SessionLocal() as db:
        for email in emails:
            user = db.scalar(select(User).where(User.email == email))
            if user is None:
                continue
            events = db.scalars(
                select(AuditEvent).where(
                    or_(AuditEvent.actor_id == user.id, AuditEvent.entity_id == str(user.id))
                )
            ).all()
            for event in events:
                db.delete(event)
            db.flush()
            db.delete(user)
        db.commit()


def test_users_endpoints_require_admin_permission(client: TestClient):
    payload = {
        "email": "otro@mining360.test",
        "full_name": "Otro Usuario",
        "role": "analista",
        "password": "ClaveSegura#2026",
    }
    assert client.get(f"{API}/users").status_code == 401
    assert client.post(f"{API}/users", json=payload).status_code == 401
    assert (
        client.post(
            f"{API}/users/me/password",
            json={"current_password": "x", "new_password": "ClaveNueva#2026"},
        ).status_code
        == 401
    )

    for email, password in [
        ("ejecutivo@mining360.demo", "Mining360!Exec"),
        ("analista@mining360.demo", "Mining360!Analyst"),
        ("operaciones@mining360.demo", "Mining360!Ops"),
    ]:
        headers = _headers_for(client, email, password)
        assert client.get(f"{API}/users", headers=headers).status_code == 403, email
        assert client.post(f"{API}/users", headers=headers, json=payload).status_code == 403, email


def test_admin_user_lifecycle_and_session_invalidation(
    client: TestClient, auth_headers: dict[str, str]
):
    from app.db.session import SessionLocal
    from app.models import AuditEvent

    email = "temp-user@mining360.test"
    initial_password = "ClaveInicial#2026"
    reset_password = "ClaveReseteada#2026"
    _cleanup_users([email])
    try:
        invalid_email = client.post(
            f"{API}/users",
            headers=auth_headers,
            json={
                "email": "no-es-correo",
                "full_name": "Usuario Temporal",
                "role": "analista",
                "password": initial_password,
            },
        )
        assert invalid_email.status_code == 422
        weak_password = client.post(
            f"{API}/users",
            headers=auth_headers,
            json={
                "email": email,
                "full_name": "Usuario Temporal",
                "role": "analista",
                "password": "corta",
            },
        )
        assert weak_password.status_code == 422
        invalid_role = client.post(
            f"{API}/users",
            headers=auth_headers,
            json={
                "email": email,
                "full_name": "Usuario Temporal",
                "role": "superadmin",
                "password": initial_password,
            },
        )
        assert invalid_role.status_code == 422

        created = client.post(
            f"{API}/users",
            headers=auth_headers,
            json={
                "email": "  Temp-User@Mining360.Test ",
                "full_name": "  Usuario   Temporal ",
                "role": "analista",
                "password": initial_password,
            },
        )
        assert created.status_code == 201, created.text
        data = created.json()
        user_id = data["id"]
        assert data["email"] == email
        assert data["full_name"] == "Usuario Temporal"
        assert data["role"] == "analista"
        assert data["role_label"] == "Analista"
        assert data["is_active"] is True
        assert data["password_changed_at"] is None
        assert "password" not in data and "password_hash" not in data

        duplicate = client.post(
            f"{API}/users",
            headers=auth_headers,
            json={
                "email": "TEMP-USER@mining360.test",
                "full_name": "Duplicado",
                "role": "analista",
                "password": initial_password,
            },
        )
        assert duplicate.status_code == 409

        listed = client.get(f"{API}/users", headers=auth_headers)
        assert listed.status_code == 200
        assert any(item["id"] == user_id for item in listed.json()["items"])
        assert {role["value"] for role in listed.json()["roles"]} == {
            "admin",
            "ejecutivo",
            "operaciones",
            "analista",
        }

        login = client.post(
            f"{API}/auth/login", json={"email": email, "password": initial_password}
        )
        assert login.status_code == 200, login.text
        user_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        assert login.json()["user"]["role"] == "analista"

        # El rol se resuelve en cada petición: el cambio aplica sin emitir un token nuevo.
        updated = client.patch(
            f"{API}/users/{user_id}",
            headers=auth_headers,
            json={"role": "ejecutivo", "full_name": "Usuario Renombrado"},
        )
        assert updated.status_code == 200, updated.text
        assert updated.json()["role"] == "ejecutivo"
        assert updated.json()["role_label"] == "Dirección Ejecutiva"
        assert updated.json()["full_name"] == "Usuario Renombrado"
        me = client.get(f"{API}/auth/me", headers=user_headers)
        assert me.status_code == 200
        assert me.json()["role"] == "ejecutivo"
        assert "scenarios:approve" in me.json()["permissions"]

        empty_patch = client.patch(f"{API}/users/{user_id}", headers=auth_headers, json={})
        assert empty_patch.status_code == 422
        noop_patch = client.patch(
            f"{API}/users/{user_id}", headers=auth_headers, json={"role": "ejecutivo"}
        )
        assert noop_patch.status_code == 200
        assert noop_patch.json()["role"] == "ejecutivo"
        missing_user = client.patch(
            f"{API}/users/00000000-0000-0000-0000-000000000000",
            headers=auth_headers,
            json={"role": "analista"},
        )
        assert missing_user.status_code == 404

        # Restablecer la contraseña invalida access y refresh emitidos antes.
        old_refresh = login.cookies.get("mining360_refresh")
        assert old_refresh
        reset = client.post(
            f"{API}/users/{user_id}/password",
            headers=auth_headers,
            json={"new_password": reset_password},
        )
        assert reset.status_code == 200, reset.text
        assert reset.json() == {"status": "password_updated", "user_id": user_id}
        assert client.get(f"{API}/auth/me", headers=user_headers).status_code == 401
        assert (
            client.post(
                f"{API}/auth/refresh", cookies={"mining360_refresh": old_refresh}
            ).status_code
            == 401
        )
        assert (
            client.post(
                f"{API}/auth/login", json={"email": email, "password": initial_password}
            ).status_code
            == 401
        )
        relogin = client.post(
            f"{API}/auth/login", json={"email": email, "password": reset_password}
        )
        assert relogin.status_code == 200, relogin.text
        user_headers = {"Authorization": f"Bearer {relogin.json()['access_token']}"}

        same_password = client.post(
            f"{API}/users/{user_id}/password",
            headers=auth_headers,
            json={"new_password": reset_password},
        )
        assert same_password.status_code == 422
        short_password = client.post(
            f"{API}/users/{user_id}/password",
            headers=auth_headers,
            json={"new_password": "corta"},
        )
        assert short_password.status_code == 422

        # Desactivar bloquea login, access y refresh; reactivar lo habilita de nuevo.
        active_refresh = relogin.cookies.get("mining360_refresh")
        assert active_refresh
        deactivated = client.patch(
            f"{API}/users/{user_id}", headers=auth_headers, json={"is_active": False}
        )
        assert deactivated.status_code == 200
        assert deactivated.json()["is_active"] is False
        assert client.get(f"{API}/auth/me", headers=user_headers).status_code == 401
        assert (
            client.post(
                f"{API}/auth/refresh", cookies={"mining360_refresh": active_refresh}
            ).status_code
            == 401
        )
        assert (
            client.post(
                f"{API}/auth/login", json={"email": email, "password": reset_password}
            ).status_code
            == 401
        )
        reactivated = client.patch(
            f"{API}/users/{user_id}", headers=auth_headers, json={"is_active": True}
        )
        assert reactivated.status_code == 200
        assert reactivated.json()["is_active"] is True
        assert (
            client.post(
                f"{API}/auth/login", json={"email": email, "password": reset_password}
            ).status_code
            == 200
        )

        with SessionLocal() as db:
            events = db.scalars(
                select(AuditEvent).where(AuditEvent.entity_id == user_id)
            ).all()
            actions = {event.action for event in events}
            assert {"user.create", "user.update", "user.password_reset"} <= actions
            # La auditoría nunca guarda contraseñas ni hashes.
            serialized = str([event.details for event in events])
            assert "password" not in serialized
            assert initial_password not in serialized and reset_password not in serialized
    finally:
        _cleanup_users([email])


def test_admin_cannot_demote_or_deactivate_self(
    client: TestClient, auth_headers: dict[str, str]
):
    me = client.get(f"{API}/auth/me", headers=auth_headers).json()
    demote = client.patch(
        f"{API}/users/{me['id']}", headers=auth_headers, json={"role": "analista"}
    )
    assert demote.status_code == 409
    assert "propio rol" in demote.json()["detail"]

    deactivate = client.patch(
        f"{API}/users/{me['id']}", headers=auth_headers, json={"is_active": False}
    )
    assert deactivate.status_code == 409
    assert "propia cuenta" in deactivate.json()["detail"]

    after = client.get(f"{API}/auth/me", headers=auth_headers)
    assert after.status_code == 200
    assert after.json()["role"] == "admin"


def test_user_can_change_own_password(client: TestClient, auth_headers: dict[str, str]):
    from app.db.session import SessionLocal
    from app.models import AuditEvent

    email = "temp-self@mining360.test"
    initial_password = "ClaveInicial#2026"
    new_password = "ClaveNueva#2026Segura"
    _cleanup_users([email])
    try:
        created = client.post(
            f"{API}/users",
            headers=auth_headers,
            json={
                "email": email,
                "full_name": "Usuario Self",
                "role": "operaciones",
                "password": initial_password,
            },
        )
        assert created.status_code == 201, created.text

        login = client.post(
            f"{API}/auth/login", json={"email": email, "password": initial_password}
        )
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        old_refresh = login.cookies.get("mining360_refresh")
        assert old_refresh

        # Contraseña actual incorrecta -> 400 (no 401, para no cerrar sesión desde el frontend).
        wrong = client.post(
            f"{API}/users/me/password",
            headers=headers,
            json={"current_password": "Incorrecta#2026", "new_password": new_password},
        )
        assert wrong.status_code == 400
        assert "actual no es correcta" in wrong.json()["detail"]

        short = client.post(
            f"{API}/users/me/password",
            headers=headers,
            json={"current_password": initial_password, "new_password": "corta"},
        )
        assert short.status_code == 422

        same = client.post(
            f"{API}/users/me/password",
            headers=headers,
            json={"current_password": initial_password, "new_password": initial_password},
        )
        assert same.status_code == 422

        # Los intentos fallidos no invalidan la sesión en curso.
        assert client.get(f"{API}/auth/me", headers=headers).status_code == 200

        changed = client.post(
            f"{API}/users/me/password",
            headers=headers,
            json={"current_password": initial_password, "new_password": new_password},
        )
        assert changed.status_code == 200, changed.text
        assert changed.json() == {"status": "password_updated"}

        # El token y el refresh usados para el cambio quedan invalidados.
        assert client.get(f"{API}/auth/me", headers=headers).status_code == 401
        assert (
            client.post(
                f"{API}/auth/refresh", cookies={"mining360_refresh": old_refresh}
            ).status_code
            == 401
        )
        assert (
            client.post(
                f"{API}/auth/login", json={"email": email, "password": initial_password}
            ).status_code
            == 401
        )
        new_login = client.post(
            f"{API}/auth/login", json={"email": email, "password": new_password}
        )
        assert new_login.status_code == 200
        new_headers = {"Authorization": f"Bearer {new_login.json()['access_token']}"}
        assert client.get(f"{API}/auth/me", headers=new_headers).status_code == 200

        with SessionLocal() as db:
            actions = db.scalars(
                select(AuditEvent.action).where(AuditEvent.actor_email == email)
            ).all()
            assert "user.password_changed" in actions
    finally:
        _cleanup_users([email])
