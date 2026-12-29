from fastapi.testclient import TestClient

API = "/api/v1"

ALL_MODEL_KEYS = {
    "open_pit",
    "haul_truck",
    "electric_shovel",
    "drill_rig",
    "primary_crusher",
    "concentrator",
    "tailings",
    "waste_dump",
    "stockpile",
    "warehouse",
    "workshop",
    "offices",
    "camp",
    "laboratory",
    "substation",
    "water_plant",
    "loadout",
    "secondary_crusher",
    "conveyor_belt",
    "milling_sag",
    "sag_mill",
    "milling_ball",
    "ball_mill",
    "flotation",
    "flotation_bank",
    "thickener",
    "thickener_tank",
    "filter_press",
    "filter_press_unit",
}


def test_scene_returns_layers_installations_and_camera(client: TestClient, auth_headers: dict[str, str]):
    response = client.get(f"{API}/digital-twin/scene", headers=auth_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["scene_code"] == "DEMO-CU-OPENPIT"
    assert body["as_of"] == "2026-12-27"
    assert "sintética" in body["data_banner"]
    camera = body["camera_home"]
    assert len(camera["position"]) == 3
    assert len(camera["target"]) == 3
    assert camera["fov"] > 0

    layers = body["layers"]
    assert len(layers) == 12
    physical = [layer for layer in layers if layer["kind"] == "physical"]
    insight = [layer for layer in layers if layer["kind"] == "insight"]
    assert len(physical) == 7
    assert len(insight) == 5
    assert {layer["code"] for layer in physical} == {
        "infraestructura",
        "produccion",
        "equipos",
        "transporte",
        "energia",
        "agua",
        "logistica",
    }
    assert {layer["code"] for layer in insight} == {
        "seguridad",
        "medio_ambiente",
        "costos",
        "riesgos",
        "proyectos",
    }
    assert [layer["sort_order"] for layer in layers] == sorted(layer["sort_order"] for layer in layers)


def test_scene_has_29_installations_with_known_models_and_layers(
    client: TestClient, auth_headers: dict[str, str]
):
    body = client.get(f"{API}/digital-twin/scene", headers=auth_headers).json()
    installations = body["installations"]
    assert len(installations) == 29
    assert {inst["model_key"] for inst in installations} == ALL_MODEL_KEYS
    layer_codes = {layer["code"] for layer in body["layers"]}
    codes = set()
    for inst in installations:
        assert inst["code"] not in codes
        codes.add(inst["code"])
        assert inst["layers"]
        assert set(inst["layers"]) <= layer_codes
        # Cada instalación tiene al menos una capa física para aparecer en la escena.
        assert any(code in layer_codes for code in inst["layers"])
        assert inst["status_kind"] in ("en_plan", "alerta", "critico", "sin_datos")
        assert inst["status_label"]
        assert isinstance(inst["local_x"], (int, float))
        assert isinstance(inst["local_y"], (int, float))
        assert isinstance(inst["local_z"], (int, float))
        assert inst["scale"] > 0

    by_code = {inst["code"]: inst for inst in installations}
    assert by_code["INST-TAJO-01"]["model_key"] == "open_pit"
    assert by_code["INST-TAJO-01"]["local_x"] == -55
    assert by_code["INST-TAJO-01"]["local_z"] == -18
    assert by_code["INST-TALLER-01"]["status_kind"] == "critico"
    for code in ("INST-BOT-01", "INST-CAMP-01", "INST-LAB-01"):
        assert by_code[code]["status_kind"] == "sin_datos"
        assert by_code[code]["status_label"] == "Sin datos"


def test_scene_exposes_four_level_hierarchy_and_gerencia_metadata(
    client: TestClient, auth_headers: dict[str, str]
):
    body = client.get(f"{API}/digital-twin/scene", headers=auth_headers).json()
    installations = body["installations"]
    by_code = {inst["code"]: inst for inst in installations}

    assert len(body["gerencias"]) == 11
    assert all(item["installation_count"] >= 0 for item in body["gerencias"])
    assert sum(item["installation_count"] for item in body["gerencias"]) == 29

    assert {inst["level"] for inst in installations} == {2, 3, 4}
    assert sum(1 for inst in installations if inst["level"] == 2) == 17
    assert sum(1 for inst in installations if inst["level"] == 3) == 6
    assert sum(1 for inst in installations if inst["level"] == 4) == 6

    assert by_code["INST-PLANTA-01"]["parent_code"] is None
    assert by_code["INST-PLANTA-01"]["level"] == 2
    assert by_code["INST-PLANTA-01"]["gerencia_code"] == "GER-OPS"
    assert by_code["INST-PLANTA-01"]["gerencia_name"]

    assert by_code["INST-CHAN-SEC-01"]["parent_code"] == "INST-PLANTA-01"
    assert by_code["INST-CHAN-SEC-01"]["level"] == 3
    assert by_code["INST-FAJA-01"]["parent_code"] == "INST-CHAN-SEC-01"
    assert by_code["INST-FAJA-01"]["level"] == 4
    assert by_code["INST-MOL-SAG-01"]["parent_code"] == "INST-PLANTA-01"
    assert by_code["INST-MOL-SAG-36-01"]["parent_code"] == "INST-MOL-SAG-01"
    assert by_code["INST-MOL-SAG-36-01"]["level"] == 4
    assert by_code["INST-MOL-SAG-36-01"]["status_kind"] == "alerta"
    assert by_code["INST-FAJA-01"]["status_kind"] == "en_plan"
    assert all(inst["model_asset_url"] is None for inst in installations)


def test_installation_detail_returns_breadcrumb_children_and_child_assets(
    client: TestClient, auth_headers: dict[str, str]
):
    parent = client.get(f"{API}/digital-twin/installations/INST-PLANTA-01", headers=auth_headers).json()
    assert len(parent["children"]) == 6
    assert {child["code"] for child in parent["children"]} == {
        "INST-CHAN-SEC-01",
        "INST-MOL-SAG-01",
        "INST-MOL-BOL-01",
        "INST-FLOT-01",
        "INST-ESP-01",
        "INST-FILT-01",
    }
    assert [item["level"] for item in parent["breadcrumb"]] == [1, 2]
    assert parent["breadcrumb"][0]["kind"] == "unit"
    assert parent["breadcrumb"][1]["installation_code"] == "INST-PLANTA-01"

    sag_group = client.get(
        f"{API}/digital-twin/installations/INST-MOL-SAG-01", headers=auth_headers
    ).json()
    assert sag_group["data_available"] is True
    assert [child["code"] for child in sag_group["children"]] == ["INST-MOL-SAG-36-01"]
    assert [item["level"] for item in sag_group["breadcrumb"]] == [1, 2, 3]

    sag = client.get(
        f"{API}/digital-twin/installations/INST-MOL-SAG-36-01", headers=auth_headers
    ).json()
    assert sag["data_available"] is True
    assert sag["installation"]["level"] == 4
    assert sag["installation"]["status_kind"] == "alerta"
    assert [item["code"] for item in sag["breadcrumb"]] == [
        "UMA-ANDES-360",
        "INST-PLANTA-01",
        "INST-MOL-SAG-01",
        "INST-MOL-SAG-36-01",
    ]
    assert [item["level"] for item in sag["breadcrumb"]] == [1, 2, 3, 4]
    assert sag["children"] == []
    assert [asset["code"] for asset in sag["assets"]] == ["SAG-01"]
    assert sag["assets"][0]["dataset"]["classification"] == "synthetic_demo"


def test_installation_detail_with_data_includes_kpis_assets_and_datasets(
    client: TestClient, auth_headers: dict[str, str]
):
    response = client.get(f"{API}/digital-twin/installations/INST-PLANTA-01", headers=auth_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["data_available"] is True
    assert "trazables" in body["availability_note"]
    assert body["installation"]["code"] == "INST-PLANTA-01"
    assert body["area_code"] == "PLA-PRO"
    assert len(body["kpis"]) == 5
    for kpi in body["kpis"]:
        assert kpi["value"] is not None
        assert kpi["dataset"]["classification"] == "synthetic_demo"
    assert len(body["assets"]) == 2
    assert all(asset["dataset"] is not None for asset in body["assets"])
    assert {layer["code"] for layer in body["layers"]} >= {"infraestructura", "produccion", "agua"}
    dataset_codes = {item["code"] for item in body["datasets"]}
    assert "DS-DEMO-OPS-2026-12" in dataset_codes
    assert "DS-DEMO-MNT-2026-12" in dataset_codes


def test_installation_detail_without_data_does_not_invent_values(
    client: TestClient, auth_headers: dict[str, str]
):
    for code in ("INST-BOT-01", "INST-CAMP-01", "INST-LAB-01"):
        response = client.get(f"{API}/digital-twin/installations/{code}", headers=auth_headers)
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["data_available"] is False
        assert "no se inventan valores" in body["availability_note"]
        assert body["kpis"] == []
        assert body["assets"] == []
        assert body["materials"] == []
        assert body["contracts"] == []
        assert body["projects"] == []
        assert body["incidents"] == []
        assert body["installation"]["status_kind"] == "sin_datos"


def test_critical_installation_detail_reflects_worst_kpi(
    client: TestClient, auth_headers: dict[str, str]
):
    body = client.get(f"{API}/digital-twin/installations/INST-TALLER-01", headers=auth_headers).json()
    assert body["data_available"] is True
    assert body["installation"]["status_kind"] == "critico"
    assert any(kpi["status"] == "critico" for kpi in body["kpis"])


def test_installation_detail_integrates_responsible_maintenance_supply_and_processes(
    client: TestClient, auth_headers: dict[str, str]
):
    response = client.get(f"{API}/digital-twin/installations/INST-PLANTA-01", headers=auth_headers)
    assert response.status_code == 200, response.text
    body = response.json()

    responsible = body["responsible"]
    assert responsible is not None
    assert responsible["code"] == "EMP-0032"
    assert responsible["area_code"] == "PLA-PRO"
    assert responsible["status"] == "activo"
    assert responsible["email"].endswith("@mineraandes360.demo")

    gerencia_manager = body["gerencia_manager"]
    assert gerencia_manager is not None
    assert gerencia_manager["code"] == "EMP-0017"
    assert gerencia_manager["gerencia_code"] == "GER-OPS"

    assert [stage["code"] for stage in body["process_stages"]] == ["MOL", "PRO", "CON"]
    assert [stage["sequence"] for stage in body["process_stages"]] == [8, 9, 10]

    maintenance = body["maintenance"]
    assert maintenance["total_count"] > 0
    assert maintenance["open_count"] > 0
    assert maintenance["overdue_count"] <= maintenance["open_count"]
    assert maintenance["last_completed"] is not None
    assert maintenance["last_completed"]["status"] == "cerrada"
    assert maintenance["last_completed"]["completed_date"]
    assert maintenance["next_scheduled"] is not None
    assert maintenance["next_scheduled"]["scheduled_date"] >= "2026-12-27"

    supply = body["supply"]
    assert supply["materials_total"] > 0
    assert supply["materials_at_risk"] > 0
    assert supply["materials_low_stock"] + supply["materials_at_risk"] > 0
    assert supply["critical_materials_total"] > 0
    assert supply["pending_orders_count"] > 0
    assert supply["pending_orders_amount_usd"] > 0
    assert supply["purchase_orders"]
    order_codes = {order["code"] for order in supply["purchase_orders"]}
    assert "PO-2026-0004" in order_codes
    assert all(order["status"] in {"emitida", "aprobada", "en_transito"} for order in supply["purchase_orders"])
    assert all(order["expected_label"] for order in supply["purchase_orders"])
    assert "DS-DEMO-LOG-2026-12" in {item["code"] for item in body["datasets"]}


def test_installation_detail_resolves_responsible_up_the_area_chain(
    client: TestClient, auth_headers: dict[str, str]
):
    body = client.get(f"{API}/digital-twin/installations/INST-TAJO-01", headers=auth_headers).json()
    responsible = body["responsible"]
    assert responsible is not None
    assert responsible["code"] == "EMP-0026"
    assert responsible["area_code"] == "MIN-OP"
    assert responsible["manager_code"] == "EMP-0017"
    assert body["gerencia_manager"]["code"] == "EMP-0017"
    assert body["process_stages"] == []


def test_installation_detail_returns_404_for_unknown_code(
    client: TestClient, auth_headers: dict[str, str]
):
    response = client.get(f"{API}/digital-twin/installations/INST-NO-EXISTE", headers=auth_headers)
    assert response.status_code == 404
    assert response.json()["detail"] == "Instalación no encontrada."
