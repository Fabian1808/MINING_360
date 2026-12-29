from fastapi.testclient import TestClient

API = "/api/v1"


def _walk(nodes: list[dict]) -> list[dict]:
    result: list[dict] = []
    for node in nodes:
        result.append(node)
        result.extend(_walk(node["children"]))
    return result


def test_org_chart_requires_authentication(client: TestClient):
    assert client.get(f"{API}/organization/org-chart").status_code == 401
    assert client.get(f"{API}/organization/employees").status_code == 401
    assert client.get(f"{API}/organization/employees/EMP-0001").status_code == 401


def test_org_chart_has_11_gerencias_and_coherent_synthetic_tree(
    client: TestClient, auth_headers: dict[str, str]
):
    response = client.get(f"{API}/organization/org-chart", headers=auth_headers)
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["classification"] == "synthetic_demo"
    assert body["classification_label"] == "Datos sintéticos de demostración"
    assert body["unit_code"] == "UMA-ANDES-360"
    assert "Andes 360" in body["unit_name"]
    assert body["total_gerencias"] == 11
    assert len(body["gerencias"]) == 11
    assert 120 <= body["total_employees"] <= 180
    assert body["total_employees"] == 164
    assert body["active_employees"] <= body["total_employees"]
    assert len(body["roots"]) == 11
    assert sum(item["headcount"] for item in body["gerencias"]) == body["total_employees"]
    assert all(item["manager"] is not None for item in body["gerencias"])

    gerencia_codes = {item["code"] for item in body["gerencias"]}
    assert gerencia_codes == {
        "GER-GG",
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
    }
    assert sum(item["area_count"] for item in body["gerencias"]) == 185

    flat = _walk(body["roots"])
    assert len(flat) == body["total_employees"]
    codes = [node["code"] for node in flat]
    assert len(codes) == len(set(codes))
    assert len({node["email"] for node in flat}) == len(flat)
    assert all(node["email"].endswith("@mineraandes360.demo") for node in flat)
    assert all(node["status"] in ("activo", "licencia", "cesado") for node in flat)
    assert all(node["status_label"] for node in flat)
    assert all(node["gerencia_code"] in gerencia_codes for node in flat)
    assert all(node["area_code"] for node in flat)

    # Jefaturas: todo nodo hijo referencia a un colaborador existente y los conteos cuadran.
    by_code = {node["code"]: node for node in flat}
    for node in flat:
        assert node["direct_reports_count"] == len(node["children"])
        if node["manager_code"] is not None:
            assert node["manager_code"] in by_code
        else:
            assert node["gerencia_code"] in gerencia_codes

    # Distribución razonable: Operaciones es la gerencia más grande y todas tienen personal.
    summaries = {item["code"]: item for item in body["gerencias"]}
    assert all(item["headcount"] > 0 for item in body["gerencias"])
    assert summaries["GER-OPS"]["headcount"] == max(item["headcount"] for item in body["gerencias"])
    assert summaries["GER-GG"]["manager"]["code"] == "EMP-0001"


def test_org_chart_filters_by_gerencia_and_rejects_unknown(
    client: TestClient, auth_headers: dict[str, str]
):
    response = client.get(
        f"{API}/organization/org-chart",
        params={"gerencia_code": "GER-TI"},
        headers=auth_headers,
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["selected_gerencia_code"] == "GER-TI"
    assert len(body["roots"]) == 1
    assert body["roots"][0]["gerencia_code"] == "GER-TI"
    flat = _walk(body["roots"])
    assert all(node["gerencia_code"] == "GER-TI" for node in flat)
    ti_summary = next(item for item in body["gerencias"] if item["code"] == "GER-TI")
    assert len(flat) == ti_summary["headcount"]

    missing = client.get(
        f"{API}/organization/org-chart",
        params={"gerencia_code": "GER-NO-EXISTE"},
        headers=auth_headers,
    )
    assert missing.status_code == 404
    assert missing.json()["detail"] == "Gerencia no encontrada."


def test_employees_list_filters_searches_and_paginates(
    client: TestClient, auth_headers: dict[str, str]
):
    response = client.get(
        f"{API}/organization/employees",
        params={"limit": 10, "offset": 5},
        headers=auth_headers,
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["classification"] == "synthetic_demo"
    assert body["total"] == 164
    assert body["filtered_total"] == 164
    assert body["limit"] == 10 and body["offset"] == 5
    assert len(body["items"]) == 10
    assert body["items"][0]["code"] == "EMP-0006"

    filtered = client.get(
        f"{API}/organization/employees",
        params={"gerencia_code": "GER-MA"},
        headers=auth_headers,
    ).json()
    assert filtered["filtered_total"] == len(filtered["items"]) > 0
    assert all(item["gerencia_code"] == "GER-MA" for item in filtered["items"])
    assert all(item["gerencia_name"] == "Gerencia de Medio Ambiente" for item in filtered["items"])

    by_position = client.get(
        f"{API}/organization/employees",
        params={"q": "Jefe de Gestión de Relaves"},
        headers=auth_headers,
    ).json()
    assert by_position["filtered_total"] >= 1
    assert all(item["position"] == "Jefe de Gestión de Relaves" for item in by_position["items"])

    by_status = client.get(
        f"{API}/organization/employees",
        params={"status": "activo"},
        headers=auth_headers,
    ).json()
    assert 160 <= by_status["filtered_total"] < by_status["total"]
    assert all(item["status"] == "activo" for item in by_status["items"])
    assert client.get(
        f"{API}/organization/employees", params={"q": "x"}, headers=auth_headers
    ).status_code == 422


def test_employee_detail_includes_manager_and_direct_reports(
    client: TestClient, auth_headers: dict[str, str]
):
    response = client.get(f"{API}/organization/employees/EMP-0001", headers=auth_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["classification"] == "synthetic_demo"
    assert body["employee"]["code"] == "EMP-0001"
    assert body["employee"]["position"] == "Gerente General"
    assert body["manager"] is None
    assert body["direct_reports"]
    assert all(item["manager_code"] == "EMP-0001" for item in body["direct_reports"])
    assert body["direct_reports"] == sorted(body["direct_reports"], key=lambda item: item["code"])

    reports = client.get(
        f"{API}/organization/employees/EMP-0002", headers=auth_headers
    ).json()
    assert reports["manager"]["code"] == "EMP-0001"
    assert reports["employee"]["direct_reports_count"] == len(reports["direct_reports"])

    missing = client.get(f"{API}/organization/employees/EMP-9999", headers=auth_headers)
    assert missing.status_code == 404
    assert missing.json()["detail"] == "Colaborador no encontrado."


def test_organization_visible_to_operaciones_role(client: TestClient):
    response = client.post(
        f"{API}/auth/login",
        json={"email": "operaciones@mining360.demo", "password": "Mining360!Ops"},
    )
    assert response.status_code == 200, response.text
    assert "organization:read" in response.json()["user"]["permissions"]
    headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
    assert client.get(f"{API}/organization/org-chart", headers=headers).status_code == 200
