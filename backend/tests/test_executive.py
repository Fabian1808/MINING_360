from fastapi.testclient import TestClient

API = "/api/v1"
NO_DATA_CODES = {"EXEC-INV", "EXEC-PRODPROD"}


def _overview(client: TestClient, headers: dict[str, str]) -> dict:
    response = client.get(f"{API}/executive/overview", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def test_overview_identifies_synthetic_demo_data(client: TestClient, auth_headers: dict[str, str]):
    body = _overview(client, auth_headers)
    banner = body["banner"]
    assert banner["classification"] == "synthetic_demo"
    assert banner["classification_label"] == "Datos sintéticos de demostración"
    assert "no representan a ninguna empresa" in banner["message"]
    assert body["as_of"] == "2026-12-27"
    unit = body["unit"]
    assert unit["code"] == "UMA-CERRO-ANDINO"
    assert "SINTÉTICA" in unit["name"].upper()
    assert unit["commodity"] == "cobre"
    assert unit["mining_method"] == "open_pit"
    assert unit["country"] == "Perú"


def test_overview_kpi_summary_matches_list(client: TestClient, auth_headers: dict[str, str]):
    body = _overview(client, auth_headers)
    kpis = body["kpis"]
    assert len(kpis) == 16
    assert all(kpi["is_executive"] for kpi in kpis)

    summary = body["summary"]
    assert summary["kpi_total"] == len(kpis)
    counted = {"en_plan": 0, "alerta": 0, "critico": 0, "sin_datos": 0}
    for kpi in kpis:
        counted[kpi["status"]] += 1
    assert summary["by_status"] == counted
    assert counted == {"en_plan": 3, "alerta": 8, "critico": 3, "sin_datos": 2}


def test_overview_kpis_without_data_are_explicit_not_estimated(
    client: TestClient, auth_headers: dict[str, str]
):
    body = _overview(client, auth_headers)
    missing = [kpi for kpi in body["kpis"] if kpi["value"] is None]
    assert {kpi["code"] for kpi in missing} == NO_DATA_CODES
    for kpi in missing:
        assert kpi["status"] == "sin_datos"
        assert kpi["status_label"] == "Sin datos"
        assert kpi["attainment_pct"] is None
        assert "no existe una observación" in kpi["status_reason"].lower()
    # Ningún KPI sin observación puede aparecer en la lista de alertas.
    alert_codes = {alert["code"] for alert in body["alerts"]}
    assert alert_codes.isdisjoint(NO_DATA_CODES)


def test_every_executive_kpi_has_traceable_dataset(client: TestClient, auth_headers: dict[str, str]):
    body = _overview(client, auth_headers)
    observed = [kpi for kpi in body["kpis"] if kpi["value"] is not None]
    assert len(observed) == 14
    for kpi in observed:
        dataset = kpi["dataset"]
        assert dataset is not None, kpi["code"]
        assert dataset["classification"] == "synthetic_demo"
        assert dataset["classification_label"] == "Dato sintético de demostración"
        assert dataset["institution"]
        assert dataset["period_covered"]
        assert dataset["quality_note"]
        assert dataset["license"]


def test_overview_alerts_are_out_of_target_and_sorted_by_severity(
    client: TestClient, auth_headers: dict[str, str]
):
    body = _overview(client, auth_headers)
    alerts = body["alerts"]
    assert len(alerts) == 11
    assert len(alerts) == sum(1 for kpi in body["kpis"] if kpi["status"] in ("critico", "alerta"))
    assert all(alert["status"] in ("critico", "alerta") for alert in alerts)
    rank = {"critico": 0, "alerta": 1}
    ranks = [rank[alert["status"]] for alert in alerts]
    assert ranks == sorted(ranks)
    assert {alert["code"] for alert in alerts if alert["status"] == "critico"} == {
        "EXEC-STOCK",
        "EXEC-BELOW",
        "EXEC-PRYDEV",
    }


def test_overview_budget_totals_are_consistent(client: TestClient, auth_headers: dict[str, str]):
    body = _overview(client, auth_headers)
    totals = {row["category"]: row for row in body["budget_totals"]}
    assert set(totals) == {"OPEX", "CAPEX"}
    lines = body["budget_lines"]
    for category in ("OPEX", "CAPEX"):
        subset = [line for line in lines if line["category"] == category]
        approved = sum(line["approved"] for line in subset)
        executed = sum(line["executed"] for line in subset)
        committed = sum(line["committed"] for line in subset)
        assert totals[category]["approved"] == approved
        assert totals[category]["executed"] == executed
        assert totals[category]["committed"] == committed
        assert abs(totals[category]["execution_pct"] - round(executed / approved * 100, 1)) <= 0.1
    assert abs(totals["OPEX"]["execution_pct"] - 67.5) <= 0.05
    assert abs(totals["CAPEX"]["execution_pct"] - 41.2) <= 0.05


def test_overview_domain_health_covers_all_domains(client: TestClient, auth_headers: dict[str, str]):
    body = _overview(client, auth_headers)
    health = body["domain_health"]
    assert len(health) == 13
    assert body["summary"]["domains_total"] == 13
    with_data = [item for item in health if item["kpi_count"] > 0]
    assert len(with_data) == 9
    assert body["summary"]["domains_with_data"] == 9
    assert body["summary"]["areas_total"] == 185
    for item in health:
        assert sum(item["counts"].values()) == item["kpi_count"]
        statuses = [kpi["status"] for kpi in item["top_issues"]]
        assert all(status in ("critico", "alerta") for status in statuses)


def test_overview_project_portfolio_metrics(client: TestClient, auth_headers: dict[str, str]):
    body = _overview(client, auth_headers)
    summary = body["project_summary"]
    assert summary["total"] == len(body["projects"]) == 4
    assert summary["deviations_over_5pp"] == 2
    assert abs(summary["weighted_spi"] - 0.937) <= 0.001
    assert abs(summary["weighted_cpi"] - 0.94) <= 0.001
    assert [p["code"] for p in body["projects"]] == ["PRY-001", "PRY-002", "PRY-003", "PRY-004"]
    assert all(p["status"] for p in body["projects"])


def test_overview_flags_critical_materials_and_expiring_contracts(
    client: TestClient, auth_headers: dict[str, str]
):
    body = _overview(client, auth_headers)
    materials = body["critical_materials"]
    assert len(materials) == 3
    assert all(m["is_critical"] for m in materials)
    assert all(m["stock_quantity"] < m["reorder_point"] for m in materials)
    assert {m["stock_status"] for m in materials} == {"bajo_minimo"}

    contracts = body["expiring_contracts"]
    assert len(contracts) == 2
    assert all(c["expiry_status"] in ("por_vencer", "vencido") for c in contracts)
    # La fecha de corte es fija (DEMO_AS_OF) para que el cálculo sea reproducible.
    assert contracts[0]["expiry_label"] == "Vence en 19 días"


def test_executive_role_can_read_overview(client: TestClient, executive_headers: dict[str, str]):
    body = _overview(client, executive_headers)
    assert len(body["kpis"]) == 16
