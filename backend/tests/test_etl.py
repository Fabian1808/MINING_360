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
    assert bad_body["duplicate_rows"] == 1
    assert bad_body["rejected_rows"] == 1


def _minimal_xlsx_b64(rows: list[list[str]]) -> str:
    import base64
    import io
    import zipfile
    from xml.sax.saxutils import escape

    def col_name(index: int) -> str:
        name = ""
        index += 1
        while index:
            index, remainder = divmod(index - 1, 26)
            name = chr(65 + remainder) + name
        return name

    body = "".join(
        '<row r="%d">%s</row>'
        % (
            row_index,
            "".join(
                '<c r="%s%d" t="inlineStr"><is><t>%s</t></is></c>'
                % (col_name(col_index), row_index, escape(str(value)))
                for col_index, value in enumerate(row)
            ),
        )
        for row_index, row in enumerate(rows, start=1)
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f"<sheetData>{body}</sheetData></worksheet>"
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("xl/worksheets/sheet1.xml", xml)
    return base64.b64encode(buffer.getvalue()).decode()


def test_data_center_overview_import_jobs_and_stub_adapters(
    client: TestClient, auth_headers: dict[str, str]
):
    overview = client.get(f"{API}/etl/overview", headers=auth_headers)
    assert overview.status_code == 200, overview.text
    body = overview.json()
    summary = body["summary"]
    assert summary["imports_total"] == 4
    assert summary["rows_total"] == 266
    assert summary["rows_loaded"] == 261
    assert summary["rows_duplicated"] == 3
    assert summary["rows_rejected"] == 2
    assert summary["load_rate_pct"] == 98.1
    assert summary["completed_imports"] == 3
    assert summary["imports_with_issues"] == 1
    assert summary["last_import_at"]
    assert len(body["import_jobs"]) == 4
    assert body["import_jobs"][0]["code"] == "IMP-2026-004"
    assert any(job["status"] == "completado_con_errores" for job in body["import_jobs"])

    listed = client.get(f"{API}/etl/import-jobs", headers=auth_headers)
    assert listed.status_code == 200
    assert len(listed.json()["items"]) == 4

    adapters = client.get(f"{API}/etl/adapters", headers=auth_headers)
    assert adapters.status_code == 200
    adapter_body = adapters.json()
    codes = {adapter["code"] for adapter in adapter_body["adapters"]}
    assert codes == {"msgraph_entra_v1", "sap_erp_v1", "gis_geojson_v1", "cad_bim_ifc_v1"}
    for adapter in adapter_body["adapters"]:
        assert adapter["status"] == "stub"
        assert adapter["required_config"]
        assert adapter["protocol"]
    assert "stub" in adapter_body["note"].lower()

    ops_headers = _headers_for(client, "operaciones@mining360.demo", "Mining360!Ops")
    for path in ("/etl/overview", "/etl/import-jobs", "/etl/adapters"):
        assert client.get(f"{API}{path}", headers=ops_headers).status_code == 403

    exec_headers = _headers_for(client, "ejecutivo@mining360.demo", "Mining360!Exec")
    assert client.get(f"{API}/etl/overview", headers=exec_headers).status_code == 200
    assert client.get(f"{API}/etl/adapters", headers=exec_headers).status_code == 200


def test_etl_validates_xlsx_and_rejects_invalid_base64(client: TestClient, auth_headers: dict[str, str]):
    xlsx_payload = _minimal_xlsx_b64(
        [
            ["periodo", "region", "producto", "volumen_tmf", "unidad", "fuente_url"],
            ["2026-12", "Arequipa", "cobre", "42150.5", "TMF", "https://www.gob.pe/minem"],
        ]
    )
    res = client.post(
        f"{API}/etl/validate",
        headers=auth_headers,
        json={"connector_code": "minem_boletin_v1", "format": "xlsx", "payload": xlsx_payload},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["valid"] is True
    assert body["format"] == "xlsx"
    assert body["row_count"] == 1
    assert body["valid_row_count"] == 1
    assert "XLSX" in body["transformations"]

    bad = client.post(
        f"{API}/etl/validate",
        headers=auth_headers,
        json={"connector_code": "minem_boletin_v1", "format": "xlsx", "payload": "no-es-base64"},
    )
    assert bad.status_code == 422
    assert "base64" in bad.json()["detail"].lower()


def test_etl_ingest_creates_dataset_and_audit_then_cleans_up(client: TestClient, auth_headers: dict[str, str]):
    from sqlalchemy import select
    from app.db.session import SessionLocal
    from app.models import DataSource, Dataset, DatasetRecord, ImportJob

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
                "file_name": "minem_prueba.csv",
            },
        )
        assert res.status_code == 201, res.text
        payload = res.json()
        assert payload["dataset_code"] == code
        assert payload["connector_status"] == "active"
        assert payload["records_persisted"] == 2
        assert payload["import_job_code"].startswith("IMP-")
        assert payload["file_name"] == "minem_prueba.csv"

        # El historial del Centro de Datos registra la carga con trazabilidad.
        jobs = client.get(f"{API}/etl/overview", headers=auth_headers).json()
        job = next(item for item in jobs["import_jobs"] if item["code"] == payload["import_job_code"])
        assert job["dataset_code"] == code
        assert job["rows_total"] == 2
        assert job["rows_loaded"] == 2
        assert job["created_by"] == "admin@mining360.demo"
        assert jobs["summary"]["imports_total"] == 5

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
                for job_row in db.scalars(select(ImportJob).where(ImportJob.dataset_code == code)).all():
                    db.delete(job_row)
                db.flush()
                db.delete(ds)
            src = db.scalar(select(DataSource).where(DataSource.code == "SRC-MINEM"))
            if src is not None:
                src.connector_status = "registered"
                src.last_verified_at = None
            db.commit()


def test_etl_ingest_xlsx_creates_import_job_and_cleans_up(client: TestClient, auth_headers: dict[str, str]):
    from sqlalchemy import select
    from app.db.session import SessionLocal
    from app.models import DataSource, Dataset, DatasetRecord, ImportJob

    code = "DS-TEST-XLSX-2026-12"
    xlsx_payload = _minimal_xlsx_b64(
        [
            ["periodo", "region", "producto", "volumen_tmf", "unidad", "fuente_url"],
            ["2026-12", "Arequipa", "cobre", "42150.5", "TMF", "https://www.gob.pe/minem"],
            ["2026-12", "Cusco", "cobre", "1200", "TMF", "https://www.gob.pe/minem"],
        ]
    )
    try:
        res = client.post(
            f"{API}/etl/ingest",
            headers=auth_headers,
            json={
                "connector_code": "minem_boletin_v1",
                "format": "xlsx",
                "payload": xlsx_payload,
                "dataset_code": code,
                "dataset_name": "Prueba ETL XLSX",
                "source_url": "https://www.gob.pe/minem",
                "classification": "public_real",
                "file_name": "boletin_minem.xlsx",
            },
        )
        assert res.status_code == 201, res.text
        body = res.json()
        assert body["format"] == "xlsx"
        assert body["records_persisted"] == 2
        assert body["import_job_code"].startswith("IMP-")
        assert body["file_name"] == "boletin_minem.xlsx"

        with SessionLocal() as db:
            ds = db.scalar(select(Dataset).where(Dataset.code == code))
            assert ds is not None
            records = db.scalars(
                select(DatasetRecord).where(DatasetRecord.dataset_id == ds.id)
            ).all()
            assert {record.payload["region"] for record in records} == {"Arequipa", "Cusco"}
    finally:
        with SessionLocal() as db:
            ds = db.scalar(select(Dataset).where(Dataset.code == code))
            if ds is not None:
                for job_row in db.scalars(select(ImportJob).where(ImportJob.dataset_code == code)).all():
                    db.delete(job_row)
                db.flush()
                db.delete(ds)
            src = db.scalar(select(DataSource).where(DataSource.code == "SRC-MINEM"))
            if src is not None:
                src.connector_status = "registered"
                src.last_verified_at = None
            db.commit()
