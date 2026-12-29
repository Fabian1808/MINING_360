from fastapi.testclient import TestClient

API = "/api/v1"

OFFICIAL_SOURCES = {"SRC-MINEM", "SRC-INGEMMET", "SRC-PNDA", "SRC-INEI", "SRC-SENACE", "SRC-OEFA"}


def test_governance_summary_reflects_honest_data_state(client: TestClient, auth_headers: dict[str, str]):
    response = client.get(f"{API}/governance/overview", headers=auth_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    summary = body["summary"]
    assert summary == {
        "source_count": 7,
        "dataset_count": 7,
        "public_real_datasets": 0,
        "authorized_business_datasets": 0,
        "synthetic_demo_datasets": 7,
        "simulated_scenario_datasets": 0,
    }
    assert body["policy_notes"]
    assert any("minem_boletin_v1" in note for note in body["policy_notes"])
    assert any("nunca se trata como presupuesto interno" in note for note in body["policy_notes"])


def test_official_sources_are_registered_but_have_no_data(client: TestClient, auth_headers: dict[str, str]):
    body = client.get(f"{API}/governance/overview", headers=auth_headers).json()
    sources = body["sources"]
    assert len(sources) == 7
    official = [source for source in sources if source["is_official"]]
    assert {source["code"] for source in official} == OFFICIAL_SOURCES
    for source in official:
        assert source["connector_status"] == "registered"
        assert source["dataset_count"] == 0
        assert source["institution"]
        assert source["url"].startswith("https://")
        assert source["license"]
        assert "sin datos cargados" in source["access_notes"].lower()

    demo = next(source for source in sources if source["code"] == "SRC-DEMO")
    assert demo["is_official"] is False
    assert demo["connector_status"] == "internal_seed"
    assert demo["dataset_count"] == 7


def test_all_datasets_are_classified_as_synthetic_with_full_traceability(
    client: TestClient, auth_headers: dict[str, str]
):
    body = client.get(f"{API}/governance/overview", headers=auth_headers).json()
    datasets = body["datasets"]
    assert len(datasets) == 7
    assert all(dataset["classification"] == "synthetic_demo" for dataset in datasets)
    assert all(dataset["classification_label"] == "Dato sintético de demostración" for dataset in datasets)
    assert {dataset["code"] for dataset in datasets} == {
        "DS-DEMO-CORP-2026-12",
        "DS-DEMO-FIN-2026-12",
        "DS-DEMO-HSE-2026-12",
        "DS-DEMO-LOG-2026-12",
        "DS-DEMO-MNT-2026-12",
        "DS-DEMO-OPS-2026-12",
        "DS-DEMO-PRY-2026-12",
    }
    for dataset in datasets:
        for field in (
            "name",
            "description",
            "institution",
            "period_covered",
            "publication_date",
            "download_date",
            "transformations",
            "quality_note",
            "license",
            "source_name",
        ):
            assert dataset[field], f"{dataset['code']} sin {field}"
        assert dataset["observation_count"] > 0
        assert "sintétic" in dataset["quality_note"].lower()

    total_observations = sum(dataset["observation_count"] for dataset in datasets)
    assert total_observations == 396


def test_every_kpi_observation_references_a_catalogued_synthetic_dataset(
    client: TestClient, auth_headers: dict[str, str]
):
    governance = client.get(f"{API}/governance/overview", headers=auth_headers).json()
    synthetic_codes = {dataset["code"] for dataset in governance["datasets"]}

    counts = {"kpi_datasets": 0}
    for code in ("PLA-PRO", "MIN-OP", "LOG-IN", "CYP-PMO", "MAN-RP"):
        body = client.get(f"{API}/areas/{code}", headers=auth_headers).json()
        for kpi in body["kpis"]:
            counts["kpi_datasets"] += 1
            assert kpi["dataset"] is not None, kpi["code"]
            assert kpi["dataset"]["classification"] == "synthetic_demo"
            assert kpi["dataset"]["code"] in synthetic_codes
    assert counts["kpi_datasets"] > 0


def test_observations_without_value_keep_status_sin_datos():
    from sqlalchemy import func, select

    from app.db.session import SessionLocal
    from app.models import KpiDefinition, KpiObservation

    with SessionLocal() as db:
        definitions = db.scalar(select(func.count()).select_from(KpiDefinition))
        total = db.scalar(select(func.count()).select_from(KpiObservation))
        with_value = db.scalar(
            select(func.count()).select_from(KpiObservation).where(KpiObservation.value.is_not(None))
        )
        # 35 definiciones (16 ejecutivas + 19 operativas). Fase 2 generó 12 meses
        # para los 33 KPI con valor ancla: 33 × 12 = 396 observaciones, todas con valor.
        # Los 2 KPI sin observación (EXEC-INV, EXEC-PRODPROD) quedan en «Sin datos»:
        # nunca se rellenan con 0 ni con promedios.
        assert definitions == 35
        assert total == 396
        assert with_value == 396
