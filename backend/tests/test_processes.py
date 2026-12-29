from fastapi.testclient import TestClient

API = "/api/v1"

EXPECTED_STAGES = ["EXP", "RES", "PLN", "PER", "CAR", "TRM", "CHA", "MOL", "PRO", "CON", "ALM", "TRP", "COM", "ENT"]


def test_value_chain_has_14_ordered_stages(client: TestClient, auth_headers: dict[str, str]):
    response = client.get(f"{API}/processes/value-chain", headers=auth_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["as_of"] == "2026-12-27"
    assert "cobre porfídico" in body["banner"]
    stages = body["stages"]
    assert [stage["code"] for stage in stages] == EXPECTED_STAGES
    assert [stage["sequence"] for stage in stages] == list(range(1, 15))

    for stage in stages:
        assert stage["name"]
        assert stage["short_description"]
        assert stage["area_code"]
        assert stage["area_name"] and stage["area_name"] != "Área no disponible"
        assert stage["gerencia_code"].startswith("GER-")
        assert len(stage["inputs"]) >= 1
        assert len(stage["outputs"]) >= 1
        assert len(stage["resources"]) >= 1
        assert len(stage["processes"]) >= 1
        assert len(stage["systems"]) >= 1
        assert len(stage["dependencies"]) >= 1
        assert len(stage["risks"]) >= 1
        assert stage["cost_driver"]
        if stage["installation_code"] is not None:
            assert stage["installation_code"].startswith("INST-")


def test_value_chain_flows_cover_material_finance_and_information(
    client: TestClient, auth_headers: dict[str, str]
):
    body = client.get(f"{API}/processes/value-chain", headers=auth_headers).json()
    flows = body["flows"]
    stage_codes = {stage["code"] for stage in body["stages"]}
    assert len(flows) == 39
    assert {flow["flow_type"] for flow in flows} == {"material", "finanzas", "informacion"}
    for flow in flows:
        assert flow["from_stage_code"] in stage_codes
        assert flow["to_stage_code"] in stage_codes
        assert flow["from_stage_code"] != flow["to_stage_code"]
        assert flow["label"]
        assert flow["description"]

    material = [flow for flow in flows if flow["flow_type"] == "material"]
    finance = [flow for flow in flows if flow["flow_type"] == "finanzas"]
    info = [flow for flow in flows if flow["flow_type"] == "informacion"]
    assert all(count >= 8 for count in (len(material), len(finance), len(info)))
    assert len(material) + len(finance) + len(info) == len(flows)
    assert any(flow["from_stage_code"] == "CHA" and flow["to_stage_code"] == "MOL" for flow in material)


def test_value_chain_has_8_transversal_flows(client: TestClient, auth_headers: dict[str, str]):
    body = client.get(f"{API}/processes/value-chain", headers=auth_headers).json()
    transversal = body["transversal_flows"]
    assert len(transversal) == 8
    assert {flow["flow_type"] for flow in transversal} == {
        "agua",
        "contratos",
        "energia",
        "finanzas",
        "informacion",
        "logistica",
        "mantenimiento",
        "personal",
    }
    for flow in transversal:
        assert flow["actor_name"]
        assert flow["label"]
        assert flow["description"]


def test_stage_installation_links_exist_in_digital_twin(
    client: TestClient, auth_headers: dict[str, str]
):
    value_chain = client.get(f"{API}/processes/value-chain", headers=auth_headers).json()
    scene = client.get(f"{API}/digital-twin/scene", headers=auth_headers).json()
    scene_codes = {inst["code"] for inst in scene["installations"]}
    linked = [stage for stage in value_chain["stages"] if stage["installation_code"]]
    assert len(linked) >= 8
    for stage in linked:
        assert stage["installation_code"] in scene_codes, stage["code"]
