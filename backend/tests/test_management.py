from fastapi.testclient import TestClient

API = "/api/v1"


def _headers_for(client: TestClient, email: str, password: str) -> dict[str, str]:
    res = client.post(f"{API}/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_change_request_approval_and_audit(client: TestClient, auth_headers: dict[str, str]):
    ops_headers = _headers_for(client, "operaciones@mining360.demo", "Mining360!Ops")
    exec_headers = _headers_for(client, "ejecutivo@mining360.demo", "Mining360!Exec")

    from sqlalchemy import select
    from app.db.session import SessionLocal
    from app.models import ChangeRequest, Project

    with SessionLocal() as db:
        project = db.scalar(select(Project).where(Project.code == "PRY-001"))
        assert project is not None
        original_status = project.status

    created_code = None
    try:
        res = client.post(
            f"{API}/management/change-requests",
            headers=ops_headers,
            json={
                "entity_type": "project_status",
                "entity_code": "PRY-001",
                "title": "Marcar proyecto en riesgo",
                "justification": "Desviación de cronograma en prueba",
                "proposed_changes": {"status": "en_riesgo"},
            },
        )
        assert res.status_code == 201, res.text
        created_code = res.json()["code"]
        assert res.json()["status"] == "pendiente"

        # Operaciones cannot approve or read audit log
        assert client.post(
            f"{API}/management/change-requests/{created_code}/review",
            headers=ops_headers,
            json={"decision": "approve", "note": "No permitido"},
        ).status_code == 403
        assert client.get(f"{API}/management/audit", headers=ops_headers).status_code == 403

        approved = client.post(
            f"{API}/management/change-requests/{created_code}/review",
            headers=exec_headers,
            json={"decision": "approve", "note": "Aprobado en comité"},
        )
        assert approved.status_code == 200
        assert approved.json()["status"] == "aprobado"

        with SessionLocal() as db:
            project = db.scalar(select(Project).where(Project.code == "PRY-001"))
            assert project is not None
            assert project.status == "en_riesgo"

        audit = client.get(f"{API}/management/audit?limit=10", headers=auth_headers)
        assert audit.status_code == 200
        assert any(ev["action"] == "change_request.approve" for ev in audit.json()["items"])
    finally:
        with SessionLocal() as db:
            project = db.scalar(select(Project).where(Project.code == "PRY-001"))
            if project is not None:
                project.status = original_status
            if created_code:
                cr = db.scalar(select(ChangeRequest).where(ChangeRequest.code == created_code))
                if cr is not None:
                    db.delete(cr)
            db.commit()
