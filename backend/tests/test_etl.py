from fastapi.testclient import TestClient

API = "/api/v1"

VALID_CSV = """periodo,region,producto,volumen_tmf,unidad,fuente_url
2026-11,Arequipa,cobre,41000.5,TMF,https://www.gob.pe/minem
2026-12,Arequipa,cobre,42150.0,TMF,https://www.gob.pe/minem
"""

INVALID_CSV = """periodo,region,producto,volumen_tmf,unidad,fuente_url
2026-13,Arequipa,cobre,-10,TMF,not-a-url
2026-12,Arequipa,cobre,100,TMF,https://www.gob.pe/minem
2026-12,Arequipa,cobre,100,TMF,https://www.gob.pe/minem
"""


def _headers_for(client: TestClient, email: str, password: str) -> dict[str, str]:
    res = client.post(f"{API}/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_list_connectors_and_rbac(client: TestClient, auth_headers: dict[str, str]):
    res = client.get(f"{API}/etl/connectors", headers=auth_headers)
    assert res.status_code == 200
    codes = {c["code"] for c in res.json()["connectors"]}
    assert {"minem_boletin_v1", "oefa_monitoreo_v1"}.issubset(codes)

    ops_headers = _headers_for(client, "operaciones@mining360.demo", "Mining360!Ops")
    assert client.post(
        f"{API}/etl/validate",
        headers=ops_headers,
        json={"connector_code": "minem_boletin_v1", "format": "csv", "payload": VALID_CSV},
    ).status_code == 403


def test_oefa_connector_flags_eca_exceedance_warning(client: TestClient, auth_headers: dict[str, str]):
    csv_payload = """periodo,estacion,parametro,valor,limite_eca,unidad,fuente_url
2026-12,AG-01,ph,6.8,8.5,pH,https://www.gob.pe/oefa
2026-12,AG-02,cobre,1.4,1.0,mg/L,https://www.gob.pe/oefa
"""
    res = client.post(
        f"{API}/etl/validate",
        headers=auth_headers,
        json={"connector_code": "oefa_monitoreo_v1", "format": "csv", "payload": csv_payload},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["valid"] is True
    assert body["valid_row_count"] == 2
    assert body["error_count"] == 0
    assert body["warning_count"] == 1
    assert any("Excedencia ECA" in issue["message"] for issue in body["issues"])


def test_etl_validate_catches_quality_errors(client: TestClient, auth_headers: dict[str, str]):
    ok = client.post(
        f"{API}/etl/validate",
        headers=auth_headers,
        json={"connector_code": "minem_boletin_v1", "format": "csv", "payload": VALID_CSV},
    )
    assert ok.status_code == 200
    body = ok.json()
    assert body["valid"] is True
    assert body["valid_row_count"] == 2
    assert body["error_count"] == 0

    bad = client.post(
        f"{API}/etl/validate",
        headers=auth_headers,
        json={"connector_code": "minem_boletin_v1", "format": "csv", "payload": INVALID_CSV},
    )
    assert bad.status_code == 200
    bad_body = bad.json()
    assert bad_body["valid"] is False
    assert bad_body["error_count"] >= 4


def test_etl_ingest_creates_dataset_and_audit_then_cleans_up(client: TestClient, auth_headers: dict[str, str]):
    from sqlalchemy import select
    from app.db.session import SessionLocal
    from app.models import DataSource, Dataset, DatasetRecord

    code = "DS-TEST-MINEM-2026-12"
    try:
        res = client.post(
            f"{API}/etl/ingest",
            headers=auth_headers,
            json={
                "connector_code": "minem_boletin_v1",
                "format": "csv",
                "payload": VALID_CSV,
                "dataset_code": code,
                "dataset_name": "Prueba ETL MINEM",
                "source_url": "https://www.gob.pe/minem",
                "classification": "public_real",
            },
        )
        assert res.status_code == 201, res.text
        assert res.json()["dataset_code"] == code
        assert res.json()["connector_status"] == "active"
        assert res.json()["records_persisted"] == 2

        # Las filas normalizadas quedan persistidas y consultables en gobernanza.
        with SessionLocal() as db:
            ds = db.scalar(select(Dataset).where(Dataset.code == code))
            assert ds is not None
            records = db.scalars(
                select(DatasetRecord).where(DatasetRecord.dataset_id == ds.id)
            ).all()
            assert len(records) == 2
            assert {record.period for record in records} == {"2026-11", "2026-12"}
            assert {record.payload["region"] for record in records} == {"Arequipa"}

        overview = client.get(f"{API}/governance/overview", headers=auth_headers).json()
        ingested = next(dataset for dataset in overview["datasets"] if dataset["code"] == code)
        assert ingested["observation_count"] == 2
        assert ingested["classification"] == "public_real"

        dup = client.post(
            f"{API}/etl/ingest",
            headers=auth_headers,
            json={
                "connector_code": "minem_boletin_v1",
                "format": "csv",
                "payload": VALID_CSV,
                "dataset_code": code,
                "dataset_name": "Duplicado",
                "source_url": "https://www.gob.pe/minem",
                "classification": "public_real",
            },
        )
        assert dup.status_code == 409
    finally:
        with SessionLocal() as db:
            ds = db.scalar(select(Dataset).where(Dataset.code == code))
            if ds is not None:
                db.delete(ds)
            src = db.scalar(select(DataSource).where(DataSource.code == "SRC-MINEM"))
            if src is not None:
                src.connector_status = "registered"
                src.last_verified_at = None
            db.commit()
