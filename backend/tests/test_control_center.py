from fastapi.testclient import TestClient

API = "/api/v1"


def test_control_center_default_uses_latest_month_and_previous_comparison(
    client: TestClient, auth_headers: dict[str, str]
):
    response = client.get(f"{API}/executive/control-center", headers=auth_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["classification"] == "synthetic_demo"
    assert body["period"]["start"] == "2026-12"
    assert body["period"]["end"] == "2026-12"
    assert body["period"]["label"].startswith("Dic 2026")
    assert body["comparison"]["start"] == "2026-11"
    assert body["comparison"]["end"] == "2026-11"
    assert body["comparison"]["available"] is True
    assert body["comparison"]["label"].startswith("Nov 2026")
    assert len(body["filters"]["available_periods"]) == 12
    assert body["filters"]["available_periods"][0]["value"] == "2026-01"
    assert body["filters"]["available_periods"][-1]["value"] == "2026-12"

    cards = {card["code"]: card for card in body["cards"]}
    assert set(cards) == {
        "processed_tpd",
        "mined_tonnes",
        "processed_tonnes",
        "recovery_pct",
        "energy_kwh_per_t",
        "water_m3_per_t",
        "active_headcount",
        "lost_time_accidents",
    }
    assert cards["processed_tpd"]["unit"] == "t/d"
    assert cards["processed_tpd"]["value"] > 40000
    assert cards["processed_tpd"]["previous_value"] is not None
    assert cards["mined_tonnes"]["unit"] == "t"
    assert cards["processed_tonnes"]["value"] > 0
    assert 70 < cards["recovery_pct"]["value"] <= 100
    assert 10 < cards["energy_kwh_per_t"]["value"] < 40
    assert 0 < cards["water_m3_per_t"]["value"] < 2
    assert cards["active_headcount"]["value"] > 0
    assert cards["lost_time_accidents"]["value"] == 0
    assert "3 incidentes totales" in cards["lost_time_accidents"]["detail"]
    assert all(card["status"] in {"mejora", "deterioro", "sin_cambio"} for card in cards.values())

    assert len(body["daily_production"]) == 27
    assert body["daily_production"][0]["date"] == "2026-12-01"
    assert body["daily_production"][-1]["date"] == "2026-12-27"
    assert len(body["monthly_production"]) == 12
    assert body["monthly_production"][0]["label"] == "Ene 2026"
    assert body["monthly_production"][-1]["month"] == "2026-12"

    trends = {trend["code"]: trend for trend in body["trends"]}
    assert len(trends) == 9
    assert all(len(trend["points"]) == 12 for trend in trends.values())
    lost_time_total = sum(point["value"] or 0 for point in trends["lost_time_accidents"]["points"])
    assert lost_time_total == 2
    incidents_total = sum(point["value"] or 0 for point in trends["total_incidents"]["points"])
    assert incidents_total == 16

    management = body["management_summary"]
    assert len(management) == 11
    assert sum(row["headcount"] for row in management) > 0
    assert sum(row["active_headcount"] for row in management) > 0
    assert all(row["gerencia_code"].startswith("GER-") for row in management)
    assert sum(row["incidents"] for row in management) == 3


def test_control_center_filter_range_and_automatic_previous_period(
    client: TestClient, auth_headers: dict[str, str]
):
    response = client.get(
        f"{API}/executive/control-center",
        params={"start": "2026-08", "end": "2026-10"},
        headers=auth_headers,
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["period"]["label"] == "Ago 2026 – Oct 2026"
    assert body["period"]["start_date"] == "2026-08-01"
    assert body["period"]["end_date"] == "2026-10-31"
    assert body["comparison"]["start"] == "2026-05"
    assert body["comparison"]["end"] == "2026-07"
    assert body["comparison"]["available"] is True

    cards = {card["code"]: card for card in body["cards"]}
    assert cards["lost_time_accidents"]["value"] == 2
    assert cards["lost_time_accidents"]["previous_value"] == 0
    assert cards["lost_time_accidents"]["status"] == "deterioro"
    assert cards["mined_tonnes"]["value"] > 0
    assert cards["mined_tonnes"]["previous_value"] > 0
    assert cards["mined_tonnes"]["delta_abs"] == round(
        cards["mined_tonnes"]["value"] - cards["mined_tonnes"]["previous_value"], 4
    )
    # Agosto a octubre tiene 92 días (31 + 30 + 31).
    assert len(body["daily_production"]) == 92

    management = body["management_summary"]
    assert sum(row["incidents"] for row in management) == 4
    assert sum(row["lost_time_accidents"] for row in management) == 2


def test_control_center_custom_comparison_and_no_comparable_data(
    client: TestClient, auth_headers: dict[str, str]
):
    custom = client.get(
        f"{API}/executive/control-center",
        params={
            "start": "2026-12",
            "end": "2026-12",
            "compare_start": "2026-09",
            "compare_end": "2026-09",
        },
        headers=auth_headers,
    )
    assert custom.status_code == 200, custom.text
    body = custom.json()
    assert body["comparison"]["start"] == "2026-09"
    assert body["comparison"]["end"] == "2026-09"
    assert body["comparison"]["available"] is True
    assert body["comparison"]["label"].startswith("Sep 2026")

    january = client.get(
        f"{API}/executive/control-center",
        params={"start": "2026-01", "end": "2026-01"},
        headers=auth_headers,
    )
    assert january.status_code == 200, january.text
    data = january.json()
    assert data["comparison"]["available"] is False
    assert data["comparison"]["reason"]
    assert all(card["previous_value"] is None for card in data["cards"])
    assert all(card["status"] == "sin_datos" for card in data["cards"])
    assert data["cards"][0]["value"] is not None


def test_control_center_validates_periods_and_auth(
    client: TestClient, auth_headers: dict[str, str]
):
    assert client.get(f"{API}/executive/control-center").status_code == 401
    invalid = client.get(
        f"{API}/executive/control-center",
        params={"start": "2027-01", "end": "2027-02"},
        headers=auth_headers,
    )
    assert invalid.status_code == 422
    reversed_range = client.get(
        f"{API}/executive/control-center",
        params={"start": "2026-10", "end": "2026-02"},
        headers=auth_headers,
    )
    assert reversed_range.status_code == 422
    bad_format = client.get(
        f"{API}/executive/control-center",
        params={"start": "2026/01"},
        headers=auth_headers,
    )
    assert bad_format.status_code == 422
