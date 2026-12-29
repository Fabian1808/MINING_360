from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db.session import SessionLocal
from app.models import (
    AttendanceMetric,
    Customer,
    DataClassification,
    Dataset,
    EnvironmentalMonitoring,
    HeadcountSnapshot,
    ImportJob,
    KpiObservation,
    Milestone,
    ProductionDaily,
    PurchaseOrder,
    PurchaseRequest,
    ResourceConsumption,
    SafetyAction,
    Sale,
    Shipment,
    Supplier,
    Training,
    WorkOrder,
)

API = "/api/v1"


def test_operations_overview_returns_12_month_coherent_operational_data(
    client: TestClient, auth_headers: dict[str, str]
):
    response = client.get(f"{API}/operations/overview", headers=auth_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["classification"] == "synthetic_demo"
    assert body["classification_label"] == "Dato sintético de demostración"
    assert body["as_of"] == "2026-12-27"
    assert body["unit_code"] == "UMA-ANDES-360"
    assert "sintética" in body["unit_name"].lower()

    monthly = body["monthly_production"]
    assert len(monthly) == 12
    assert [m["month"] for m in monthly] == [
        f"2026-{month:02d}" for month in range(1, 13)
    ]
    assert all(m["processed_tonnes"] > 0 for m in monthly)
    assert all(m["recovery_pct"] > 70 for m in monthly)
    assert all(m["head_grade_pct"] > 0.3 for m in monthly)
    assert all(m["energy_kwh_per_t"] > 10 for m in monthly)
    assert all(m["unit_cost_usd_lb"] > 1 for m in monthly)
    # Coherencia física: concentrado deriva de finos de cobre y estos de procesado × ley × recuperación.
    for m in monthly:
        expected_fine = m["processed_tonnes"] * (m["head_grade_pct"] / 100) * (m["recovery_pct"] / 100)
        assert abs(m["copper_fine_tonnes"] - expected_fine) / expected_fine < 0.02
        assert abs(m["concentrate_tonnes"] - m["copper_fine_tonnes"] / 0.28) / m["concentrate_tonnes"] < 0.02

    summary = body["summary"]
    assert summary["production_days"] == 361
    assert summary["work_orders_total"] == 28
    assert summary["work_orders_overdue"] >= 1
    assert summary["suppliers_total"] == 8
    assert summary["purchase_requests_total"] == 16
    assert summary["purchase_orders_total"] == 12
    assert summary["customers_total"] == 5
    assert summary["shipments_total"] == 12
    assert summary["sales_revenue_usd"] > 0
    assert summary["environmental_records"] == 36
    assert summary["environmental_non_compliant"] >= 1
    assert summary["safety_actions_total"] == 16
    assert summary["latest_headcount"] > summary["latest_active_headcount"] > 0
    assert summary["trainings_total"] == 12
    assert summary["milestones_total"] == 12
    assert summary["milestones_completed"] >= 4
    assert summary["import_jobs_total"] == 4
    assert summary["import_rows_rejected"] == 2


def test_operations_blocks_expose_linked_entities(
    client: TestClient, auth_headers: dict[str, str]
):
    body = client.get(f"{API}/operations/overview", headers=auth_headers).json()
    assert len(body["work_orders"]["items"]) == 28
    assert all(item["asset_code"] for item in body["work_orders"]["items"])
    assert len(body["supply"]["suppliers"]) == 8
    assert len(body["supply"]["purchase_orders"]) == 12
    assert all(po["supplier_code"] and po["total_amount"] > 0 for po in body["supply"]["purchase_orders"])
    assert len(body["commercial"]["shipments"]) == 12
    assert all(s["customer_code"] and s["quantity_dry_tonnes"] > 0 for s in body["commercial"]["shipments"])
    assert len(body["commercial"]["sales"]) == 12
    assert len(body["hse"]["monitoring"]) == 36
    assert len(body["hse"]["resource_consumption"]) == 60
    assert {r["resource_type"] for r in body["hse"]["resource_consumption"]} == {
        "energia", "agua", "combustible", "residuos", "emisiones",
    }
    assert len(body["hse"]["safety_actions"]) == 16
    assert len(body["hr"]["latest_headcount"]) == 11
    assert body["hr"]["latest_period_label"].startswith("Dic 2026")
    assert len(body["hr"]["trainings"]) == 12
    assert len(body["hr"]["attendance_metrics"]) == 132
    assert len(body["projects"]["milestones"]) == 12
    assert all(m["project_code"] for m in body["projects"]["milestones"])
    assert len(body["governance"]["import_jobs"]) == 4


def test_kpi_series_returns_12_months_and_filters_codes(
    client: TestClient, auth_headers: dict[str, str]
):
    response = client.get(
        f"{API}/operations/series",
        params={"kpi_codes": "EXEC-PROD,KPI-PLA-REC,KPI-PLA-ENER"},
        headers=auth_headers,
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["classification"] == "synthetic_demo"
    assert body["months"] == 12
    assert len(body["periods"]) == 12
    assert [s["code"] for s in body["series"]] == ["EXEC-PROD", "KPI-PLA-ENER", "KPI-PLA-REC"]
    for series in body["series"]:
        assert len(series["points"]) == 12
        assert all(point["value"] is not None for point in series["points"])
        assert all(point["dataset_code"] == "DS-DEMO-OPS-2026-12" for point in series["points"])

    prod = next(s for s in body["series"] if s["code"] == "EXEC-PROD")
    assert prod["points"][-1]["value"] == 48250.0
    assert "Dic 2026" in prod["points"][-1]["period_label"]


def test_operational_records_keep_synthetic_traceability_and_no_data_rule():
    with SessionLocal() as db:
        synthetic_ids = set(
            db.scalars(
                select(Dataset.id).where(Dataset.classification == DataClassification.SYNTHETIC_DEMO)
            ).all()
        )
        for model in (
            ProductionDaily, WorkOrder, Supplier, PurchaseRequest, PurchaseOrder,
            Customer, Shipment, Sale, EnvironmentalMonitoring, ResourceConsumption,
            SafetyAction, HeadcountSnapshot, Training, AttendanceMetric, Milestone,
        ):
            dataset_ids = set(db.scalars(select(model.dataset_id).distinct()).all())
            assert dataset_ids, model.__name__
            assert dataset_ids <= synthetic_ids, model.__name__
        assert db.scalar(select(func.count()).select_from(ProductionDaily)) == 361
        assert db.scalar(select(func.count()).select_from(KpiObservation)) == 396
        # Sin datos nunca se imputa: los KPI sin ancla siguen sin observaciones.
        from app.models import KpiDefinition

        for code in ("EXEC-INV", "EXEC-PRODPROD"):
            kpi = db.scalar(select(KpiDefinition).where(KpiDefinition.code == code))
            count = db.scalar(
                select(func.count()).select_from(KpiObservation).where(KpiObservation.kpi_id == kpi.id)
            )
            assert count == 0


def test_regenerate_demo_is_idempotent_and_preserves_totals():
    from app.seed.regenerate_demo import regenerate_operational_history

    with SessionLocal() as db:
        before = db.scalar(select(func.count()).select_from(ProductionDaily))
        sales_before = db.scalar(select(func.sum(Sale.revenue_usd)))
        wo_before = db.scalar(select(func.count()).select_from(WorkOrder))
        counts = regenerate_operational_history(db)
        assert counts["production_daily"] == 361
        assert counts["kpi_observations"] == 396
        assert counts["work_orders"] == 28
        assert db.scalar(select(func.count()).select_from(ProductionDaily)) == before
        assert db.scalar(select(func.count()).select_from(WorkOrder)) == wo_before
        assert db.scalar(select(func.sum(Sale.revenue_usd))) == sales_before
