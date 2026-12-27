from fastapi.testclient import TestClient

API = "/api/v1"


def _headers_for(client: TestClient, email: str, password: str) -> dict[str, str]:
    res = client.post(f"{API}/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_scenario_lifecycle_and_rbac(client: TestClient, auth_headers: dict[str, str]):
    ops_headers = _headers_for(client, "operaciones@mining360.demo", "Mining360!Ops")
    analyst_headers = _headers_for(client, "analista@mining360.demo", "Mining360!Analyst")
    exec_headers = _headers_for(client, "ejecutivo@mining360.demo", "Mining360!Exec")

    code = "ESC-TEST-01"
    # Operaciones cannot write scenarios
    assert client.post(
        f"{API}/scenarios",
        headers=ops_headers,
        json={
            "code": code,
            "name": "No permitido",
            "kpis": [{"kpi_code": "EXEC-PROD", "simulated_value": 100.0}],
        },
    ).status_code == 403

    created = client.post(
        f"{API}/scenarios",
        headers=analyst_headers,
        json={
            "code": code,
            "name": "Recuperación mejorada",
            "description": "Prueba ciclo completo",
            "assumptions": {"energia": "+2%"},
            "kpis": [
                {"kpi_code": "EXEC-PROD", "simulated_value": 51000.0},
                {"kpi_code": "EXEC-INV", "simulated_value": 25.0},
            ],
        },
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["status"] == "borrador"
    assert body["classification"] == "simulated_scenario"
    # EXEC-INV has no baseline observation; delta must remain None (never imputed zero)
    inv_row = next(k for k in body["kpis"] if k["kpi_code"] == "EXEC-INV")
    assert inv_row["baseline_value"] is None
    assert inv_row["delta_abs"] is None

    submitted = client.post(f"{API}/scenarios/{code}/submit", headers=analyst_headers)
    assert submitted.status_code == 200
    assert submitted.json()["status"] == "en_revision"

    # Analyst cannot approve
    assert client.post(
        f"{API}/scenarios/{code}/decision",
        headers=analyst_headers,
        json={"decision": "approve", "note": "Self approve"},
    ).status_code == 403

    # Executive rejects, then cleanup delete
    rejected = client.post(
        f"{API}/scenarios/{code}/decision",
        headers=exec_headers,
        json={"decision": "reject", "note": "Ajustar supuestos"},
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rechazado"

    # Ensure executive overview stays unaffected
    overview = client.get(f"{API}/executive/overview", headers=auth_headers).json()
    assert overview["summary"]["by_status"] == {"en_plan": 3, "alerta": 8, "critico": 3, "sin_datos": 2}

    deleted = client.delete(f"{API}/scenarios/{code}", headers=auth_headers)
    assert deleted.status_code == 200


def test_approved_scenario_materializes_isolated_dataset(client: TestClient, auth_headers: dict[str, str]):
    from sqlalchemy import select
    from app.db.session import SessionLocal
    from app.models import Dataset, Scenario

    exec_headers = _headers_for(client, "ejecutivo@mining360.demo", "Mining360!Exec")
    code = "ESC-APPR-01"
    ds_code = f"DS-SIM-{code}"
    try:
        assert client.post(
            f"{API}/scenarios",
            headers=exec_headers,
            json={
                "code": code,
                "name": "Escenario aprobado",
                "kpis": [{"kpi_code": "EXEC-PROD", "simulated_value": 52000.0}],
            },
        ).status_code == 201
        assert client.post(f"{API}/scenarios/{code}/submit", headers=exec_headers).status_code == 200
        approved = client.post(
            f"{API}/scenarios/{code}/decision",
            headers=exec_headers,
            json={"decision": "approve", "note": "Aprobado en comité"},
        )
        assert approved.status_code == 200, approved.text
        assert approved.json()["dataset_code"] == ds_code

        gov = client.get(f"{API}/governance/overview", headers=auth_headers).json()
        assert gov["summary"]["simulated_scenario_datasets"] >= 1
        assert any(d["code"] == ds_code and d["classification"] == "simulated_scenario" for d in gov["datasets"])
    finally:
        with SessionLocal() as db:
            sc = db.scalar(select(Scenario).where(Scenario.code == code))
            if sc is not None:
                db.delete(sc)
                db.flush()
            ds = db.scalar(select(Dataset).where(Dataset.code == ds_code))
            if ds is not None:
                db.delete(ds)
            db.commit()
