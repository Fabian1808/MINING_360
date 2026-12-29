from fastapi.testclient import TestClient

API = "/api/v1"


def _count_nodes(nodes: list[dict]) -> int:
    return sum(1 + _count_nodes(node["children"]) for node in nodes)


def test_inventory_lists_13_domains_and_185_areas(client: TestClient, auth_headers: dict[str, str]):
    response = client.get(f"{API}/areas", headers=auth_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total_domains"] == 13
    assert len(body["domains"]) == 13
    assert body["total_areas"] == 185

    counted = 0
    for domain in body["domains"]:
        nodes = _count_nodes(domain["areas"])
        assert nodes == domain["area_count"], domain["code"]
        counted += nodes
        assert domain["status"] in ("en_plan", "alerta", "critico", "sin_datos")
        for node in domain["areas"]:
            assert node["code"]
            assert node["name"]
            assert node["owner_role"]
    assert counted == 185


def test_domains_without_data_report_no_indicators(client: TestClient, auth_headers: dict[str, str]):
    body = client.get(f"{API}/areas", headers=auth_headers).json()
    domains = {domain["code"]: domain for domain in body["domains"]}
    for code in ("geology", "hr_services", "legal"):
        assert domains[code]["status"] == "sin_datos"
        assert domains[code]["status_label"] == "Sin indicadores cargados"


def test_domain_critical_when_any_child_is_critical(client: TestClient, auth_headers: dict[str, str]):
    body = client.get(f"{API}/areas", headers=auth_headers).json()
    domains = {domain["code"]: domain for domain in body["domains"]}
    assert domains["maintenance"]["status"] == "critico"
    assert domains["supply_chain"]["status"] == "critico"
    assert domains["contracts_projects"]["status"] == "critico"
    assert domains["processing"]["status"] == "alerta"


def _find_node(nodes: list[dict], code: str) -> dict | None:
    for node in nodes:
        if node["code"] == code:
            return node
        found = _find_node(node["children"], code)
        if found:
            return found
    return None


def test_inventory_nests_subareas_hierarchically(client: TestClient, auth_headers: dict[str, str]):
    body = client.get(f"{API}/areas", headers=auth_headers).json()
    processing = next(domain for domain in body["domains"] if domain["code"] == "processing")
    planta = _find_node(processing["areas"], "PLA-PRO")
    assert planta is not None
    assert planta["kpi_count"] == 9  # 6 directos + 3 de subáreas
    assert len(planta["children"]) > 0
    # Las subáreas cuelgan de su área padre y no se duplican en la raíz del dominio.
    root_codes = {node["code"] for node in processing["areas"]}
    child_codes = {child["code"] for child in planta["children"]}
    assert root_codes.isdisjoint(child_codes)


def test_area_detail_includes_traceable_kpis_and_related_records(
    client: TestClient, auth_headers: dict[str, str]
):
    response = client.get(f"{API}/areas/PLA-PRO", headers=auth_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["area"]["code"] == "PLA-PRO"
    assert body["area"]["name"] == "Planta Concentradora"
    assert body["area"]["domain_code"] == "processing"
    assert body["path"][-1]["code"] == "PLA-PRO"
    assert body["status"] == "alerta"

    kpi_codes = {kpi["code"] for kpi in body["kpis"]}
    assert {"EXEC-PROD", "KPI-PLA-DISP", "KPI-PLA-REC", "KPI-PLA-AGUA"} <= kpi_codes
    for kpi in body["kpis"]:
        assert kpi["dataset"] is not None
        assert kpi["dataset"]["classification"] == "synthetic_demo"
        assert kpi["status_reason"]

    assert len(body["budget_lines"]) == 2
    assert all(line["area_code"] == "PLA-PRO" for line in body["budget_lines"])
    assert len(body["installations"]) == 1
    assert body["installations"][0]["code"] == "INST-PLANTA-01"
    assert len(body["assets"]) == 2
    assert all(asset["dataset"] is not None for asset in body["assets"])
    # Las 15 subáreas cuelgan de la Planta Concentradora.
    assert len(body["children"]) == 15
    assert {child["code"] for child in body["children"]} >= {"PLA-CH", "PLA-MO", "PLA-FL", "PLA-RM"}
    # Los datasets se deduplican por código.
    assert [item["code"] for item in body["datasets"]] == [
        "DS-DEMO-OPS-2026-12",
        "DS-DEMO-MNT-2026-12",
        "DS-DEMO-FIN-2026-12",
    ]


def test_area_detail_links_subarea_with_process_stage_and_installation(
    client: TestClient, auth_headers: dict[str, str]
):
    body = client.get(f"{API}/areas/PLA-CH", headers=auth_headers).json()
    assert body["area"]["code"] == "PLA-CH"
    assert [ancestor["code"] for ancestor in body["path"]] == ["PLA-PRO", "PLA-CH"]
    assert [stage["code"] for stage in body["process_stages"]] == ["CHA"]
    assert [inst["code"] for inst in body["installations"]] == [
        "INST-CHAN-01",
        "INST-CHAN-SEC-01",
        "INST-FAJA-01",
    ]
    assert len(body["kpis"]) == 1
    assert body["kpis"][0]["dataset"]["classification"] == "synthetic_demo"


def test_area_detail_includes_business_records_and_incidents(
    client: TestClient, auth_headers: dict[str, str]
):
    materials_area = client.get(f"{API}/areas/MAN-RP", headers=auth_headers).json()
    assert len(materials_area["materials"]) == 6
    assert {m["stock_status"] for m in materials_area["materials"]} >= {"bajo_minimo", "normal"}
    assert len(materials_area["contracts"]) == 1
    assert materials_area["contracts"][0]["expiry_label"] == "Vigente por 45 días"

    transport = client.get(f"{API}/areas/LOG-TR", headers=auth_headers).json()
    assert len(transport["contracts"]) == 1
    contract = transport["contracts"][0]
    assert contract["expiry_status"] == "por_vencer"
    assert contract["expiry_label"] == "Vence en 28 días"

    project_area = client.get(f"{API}/areas/MIN-DM", headers=auth_headers).json()
    assert len(project_area["projects"]) == 1
    project = project_area["projects"][0]
    assert project["code"] == "PRY-003"
    assert project["spi"] is not None and project["cpi"] is not None
    assert project["schedule_variance_pp"] < -5.0

    incident_area = client.get(f"{API}/areas/PLA-MO", headers=auth_headers).json()
    assert len(incident_area["incidents"]) == 1
    assert incident_area["incidents"][0]["incident_type_label"]


def test_area_without_kpis_reports_no_data(client: TestClient, auth_headers: dict[str, str]):
    response = client.get(f"{API}/areas/GEO-EX", headers=auth_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "sin_datos"
    assert body["status_label"] == "Sin datos"
    assert body["kpis"] == []
    assert body["datasets"] == []
    assert body["assets"] == []
    assert body["budget_lines"] == []
    # La etapa de proceso y las subáreas siguen visibles aunque no existan KPI.
    assert [stage["code"] for stage in body["process_stages"]] == ["EXP"]
    assert len(body["children"]) == 11


def test_area_detail_returns_404_for_unknown_code(client: TestClient, auth_headers: dict[str, str]):
    response = client.get(f"{API}/areas/NO-EXISTE", headers=auth_headers)
    assert response.status_code == 404
    assert response.json()["detail"] == "Área no encontrada."
