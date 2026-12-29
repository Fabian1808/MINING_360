from fastapi.testclient import TestClient

API = "/api/v1"

MODULES = [
    "GER-OPS",
    "GER-MNT",
    "GER-LOG",
    "GER-FIN",
    "GER-RRHH",
    "GER-SSO",
    "GER-MA",
    "GER-TI",
    "GER-PRY",
    "GER-COM",
]


def _headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    response = client.post(f"{API}/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_gerencias_requires_gerencias_read_permission(client: TestClient):
    headers = _headers(client, "operaciones@mining360.demo", "Mining360!Ops")
    assert client.get(f"{API}/gerencias", headers=headers).status_code == 403
    assert client.get(f"{API}/gerencias/GER-OPS", headers=headers).status_code == 403


def test_gerencias_list_returns_ten_modules(client: TestClient, auth_headers: dict[str, str]):
    response = client.get(f"{API}/gerencias", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["classification"] == "synthetic_demo"
    assert body["unit_code"] == "UMA-ANDES-360"
    assert [item["code"] for item in body["modules"]] == MODULES
    for module in body["modules"]:
        assert module["name"]
        assert module["kpi_count"] >= 1
        assert module["headcount"] >= 1
        assert module["area_count"] >= 1
        assert module["status"] in {"en_plan", "alerta", "critico", "sin_datos"}


def test_each_gerencia_module_has_own_data(client: TestClient, auth_headers: dict[str, str]):
    for code in MODULES:
        response = client.get(f"{API}/gerencias/{code}", headers=auth_headers)
        assert response.status_code == 200, (code, response.text[:300])
        body = response.json()
        assert body["classification"] == "synthetic_demo"
        assert body["gerencia"]["code"] == code
        assert body["gerencia"]["name"]
        assert body["gerencia"]["manager"] is not None
        assert body["gerencia"]["headcount"] >= 1
        assert len(body["summary"]) == 4, code
        assert len(body["kpis"]) >= 1, code
        assert len(body["charts"]) >= 2, code
        assert len(body["tables"]) >= 2, code
        assert len(body["areas"]) >= 1, code
        assert len(body["datasets"]) >= 1, code
        for tile in body["summary"]:
            assert tile["value"] not in {"", "Ver KPI", "-"}, (code, tile)
        for chart in body["charts"]:
            assert chart["categories"] and chart["series"], (code, chart["key"])
        for table in body["tables"]:
            assert table["columns"], (code, table["key"])
            assert table["rows"], (code, table["key"])
            keys = {col["key"] for col in table["columns"]}
            for row in table["rows"]:
                assert set(row) == keys, (code, table["key"])


def test_gerencia_domain_specific_tables(client: TestClient, auth_headers: dict[str, str]):
    expected_tables = {
        "GER-OPS": {"monthly_production", "operations_installations", "operations_areas"},
        "GER-MNT": {"assets", "work_orders"},
        "GER-LOG": {"materials", "purchase_orders", "purchase_requests", "suppliers"},
        "GER-FIN": {"budget_lines", "monthly_cost"},
        "GER-RRHH": {"headcount_by_gerencia", "trainings", "attendance"},
        "GER-SSO": {"incidents", "safety_actions"},
        "GER-MA": {"monitoring", "resources"},
        "GER-TI": {"datasets", "import_jobs"},
        "GER-PRY": {"projects", "milestones", "contracts"},
        "GER-COM": {"shipments", "sales", "customers"},
    }
    for code, tables in expected_tables.items():
        body = client.get(f"{API}/gerencias/{code}", headers=auth_headers).json()
        assert {t["key"] for t in body["tables"]} == tables, code


def test_gerencia_unknown_code_returns_404(client: TestClient, auth_headers: dict[str, str]):
    response = client.get(f"{API}/gerencias/GER-XXX", headers=auth_headers)
    assert response.status_code == 404
    assert response.json()["detail"] == "Módulo de gerencia no encontrado."
