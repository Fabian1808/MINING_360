from fastapi.testclient import TestClient

API = "/api/v1"


def test_search_finds_areas_installations_and_kpis(client: TestClient, auth_headers: dict[str, str]):
    response = client.get(f"{API}/search", params={"q": "planta"}, headers=auth_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["query"] == "planta"
    assert 0 < len(body["results"]) <= 24
    types = {result["type"] for result in body["results"]}
    assert "area" in types
    assert "installation" in types
    for result in body["results"]:
        assert result["href"].startswith("/")
        assert result["title"]
        assert result["subtitle"]

    area = next(result for result in body["results"] if result["type"] == "area")
    assert area["href"] == f"/areas/{area['code']}"
    inst = next(result for result in body["results"] if result["type"] == "installation")
    assert inst["href"] == f"/digital-twin?installation={inst['code']}"


def test_search_is_case_insensitive_and_matches_codes(client: TestClient, auth_headers: dict[str, str]):
    by_code = client.get(f"{API}/search", params={"q": "INST-TAJO"}, headers=auth_headers).json()
    assert any(result["code"] == "INST-TAJO-01" for result in by_code["results"])

    mixed = client.get(f"{API}/search", params={"q": "TaJo"}, headers=auth_headers).json()
    assert any(result["code"] == "INST-TAJO-01" for result in mixed["results"])


def test_search_finds_projects_assets_and_contracts(client: TestClient, auth_headers: dict[str, str]):
    project = client.get(f"{API}/search", params={"q": "PRY-001"}, headers=auth_headers).json()
    assert any(result["type"] == "project" and result["code"] == "PRY-001" for result in project["results"])

    asset = client.get(f"{API}/search", params={"q": "MOL-01"}, headers=auth_headers).json()
    assert any(result["type"] == "asset" and result["code"] == "MOL-01" for result in asset["results"])
    assert any(
        result["href"] == "/digital-twin?installation=INST-PLANTA-01" and result["type"] == "asset"
        for result in asset["results"]
    )

    contract = client.get(f"{API}/search", params={"q": "CTR-"}, headers=auth_headers).json()
    assert any(result["type"] == "contract" for result in contract["results"])


def test_search_returns_empty_results_for_unknown_term(client: TestClient, auth_headers: dict[str, str]):
    body = client.get(f"{API}/search", params={"q": "zzzz-no-existe"}, headers=auth_headers).json()
    assert body["results"] == []


def test_search_validates_minimum_length(client: TestClient, auth_headers: dict[str, str]):
    assert client.get(f"{API}/search", params={"q": "a"}, headers=auth_headers).status_code == 422
    assert client.get(f"{API}/search", headers=auth_headers).status_code == 422


def test_search_finds_employees_and_process_stages(client: TestClient, auth_headers: dict[str, str]):
    employee = client.get(f"{API}/search", params={"q": "EMP-0001"}, headers=auth_headers).json()
    found = next(result for result in employee["results"] if result["type"] == "employee")
    assert found["code"] == "EMP-0001"
    assert found["href"] == "/organization?employee=EMP-0001"

    by_position = client.get(
        f"{API}/search", params={"q": "Gerente General"}, headers=auth_headers
    ).json()
    assert any(
        result["type"] == "employee" and result["code"] == "EMP-0001"
        for result in by_position["results"]
    )

    process = client.get(f"{API}/search", params={"q": "Molienda"}, headers=auth_headers).json()
    stage = next(result for result in process["results"] if result["type"] == "process")
    assert stage["href"].startswith("/processes?stage=")
