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


def test_scene_has_17_installations_with_known_models_and_layers(
    client: TestClient, auth_headers: dict[str, str]
):
    body = client.get(f"{API}/digital-twin/scene", headers=auth_headers).json()
    installations = body["installations"]
    assert len(installations) == 17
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


def test_installation_detail_returns_404_for_unknown_code(
    client: TestClient, auth_headers: dict[str, str]
):
    response = client.get(f"{API}/digital-twin/installations/INST-NO-EXISTE", headers=auth_headers)
    assert response.status_code == 404
    assert response.json()["detail"] == "Instalación no encontrada."
