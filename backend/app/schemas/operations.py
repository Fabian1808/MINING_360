from typing import Any, Literal

from pydantic import BaseModel, Field


class OperationsSummary(BaseModel):
    production_days: int
    latest_processed_tpd: float | None = None
    latest_recovery_pct: float | None = None
    latest_unit_cost_usd_lb: float | None = None
    total_mined_tonnes: float
    total_processed_tonnes: float
    total_concentrate_tonnes: float
    total_copper_fine_tonnes: float
    work_orders_total: int
    work_orders_open: int
    work_orders_overdue: int
    suppliers_total: int
    purchase_requests_total: int
    purchase_orders_total: int
    purchase_orders_committed_usd: float
    customers_total: int
    shipments_total: int
    shipments_delivered: int
    sales_revenue_usd: float
    environmental_records: int
    environmental_non_compliant: int
    safety_actions_total: int
    safety_actions_open: int
    latest_headcount: int
    latest_active_headcount: int
    trainings_total: int
    milestones_total: int
    milestones_completed: int
    milestones_overdue: int
    import_jobs_total: int
    import_rows_loaded: int
    import_rows_rejected: int
    import_rows_duplicated: int


class MonthlyProductionPoint(BaseModel):
    month: str
    label: str
    days: int
    mined_tonnes: float
    processed_tonnes: float
    processed_tpd: float
    concentrate_tonnes: float
    copper_fine_tonnes: float
    recovery_pct: float
    head_grade_pct: float
    energy_kwh: float
    water_m3: float
    energy_kwh_per_t: float | None = None
    water_m3_per_t: float | None = None
    unit_cost_usd_lb: float


class KpiSeriesPoint(BaseModel):
    period_label: str
    period_start: str
    period_end: str
    value: float | None = None
    target_value: float | None = None
    dataset_code: str | None = None


class KpiSeries(BaseModel):
    code: str
    name: str
    unit: str | None = None
    domain_code: str
    assessment_mode: str
    target_value: float | None = None
    is_executive: bool = False
    points: list[KpiSeriesPoint] = Field(default_factory=list)


class SeriesResponse(BaseModel):
    classification: Literal["synthetic_demo"]
    classification_label: str
    as_of: str
    months: int
    periods: list[dict[str, str]]
    series: list[KpiSeries]


class OperationsOverview(BaseModel):
    classification: Literal["synthetic_demo"]
    classification_label: str
    as_of: str
    unit_code: str
    unit_name: str
    banner: str
    summary: OperationsSummary
    monthly_production: list[MonthlyProductionPoint]
    work_orders: dict[str, Any]
    supply: dict[str, Any]
    commercial: dict[str, Any]
    hse: dict[str, Any]
    hr: dict[str, Any]
    projects: dict[str, Any]
    governance: dict[str, Any]
