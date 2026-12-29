from typing import Literal

from pydantic import BaseModel, Field


class MonthOption(BaseModel):
    value: str
    label: str


class PeriodInfo(BaseModel):
    start: str
    end: str
    label: str
    start_date: str
    end_date: str
    months: list[str] = Field(default_factory=list)


class ComparisonInfo(BaseModel):
    start: str
    end: str
    label: str
    available: bool
    reason: str | None = None


class FilterInfo(BaseModel):
    available_periods: list[MonthOption]
    default_start: str
    default_end: str
    selected_start: str
    selected_end: str
    compare_start: str | None = None
    compare_end: str | None = None


class ControlCard(BaseModel):
    code: str
    label: str
    unit: str | None = None
    value: float | None = None
    previous_value: float | None = None
    delta_abs: float | None = None
    delta_pct: float | None = None
    better: Literal["higher", "lower"] = "higher"
    status: Literal["mejora", "deterioro", "sin_cambio", "sin_datos"] = "sin_datos"
    detail: str | None = None


class TrendPoint(BaseModel):
    month: str
    label: str
    value: float | None = None


class TrendMetric(BaseModel):
    code: str
    label: str
    unit: str | None = None
    better: Literal["higher", "lower"] = "higher"
    points: list[TrendPoint] = Field(default_factory=list)


class DailyPoint(BaseModel):
    date: str
    mined_tonnes: float
    processed_tonnes: float
    processed_tpd: float
    head_grade_pct: float
    recovery_pct: float
    copper_fine_tonnes: float
    concentrate_tonnes: float
    energy_kwh: float
    water_m3: float
    unit_cost_usd_lb: float


class MonthlyProductionPoint(BaseModel):
    month: str
    label: str
    days: int
    mined_tonnes: float
    processed_tonnes: float
    processed_tpd: float
    copper_fine_tonnes: float
    concentrate_tonnes: float
    head_grade_pct: float
    recovery_pct: float
    energy_kwh: float
    water_m3: float
    energy_kwh_per_t: float | None = None
    water_m3_per_t: float | None = None
    active_headcount: int | None = None
    lost_time_accidents: int
    total_incidents: int


class ManagementSummaryRow(BaseModel):
    gerencia_code: str
    gerencia_name: str
    headcount: int
    active_headcount: int
    absenteeism_pct: float | None = None
    overtime_hours: float | None = None
    new_hires: int = 0
    terminations: int = 0
    incidents: int = 0
    lost_time_accidents: int = 0
    safety_actions_open: int = 0


class ControlCenterResponse(BaseModel):
    classification: Literal["synthetic_demo"]
    classification_label: str
    as_of: str
    banner: str
    filters: FilterInfo
    period: PeriodInfo
    comparison: ComparisonInfo
    cards: list[ControlCard]
    trends: list[TrendMetric]
    daily_production: list[DailyPoint]
    monthly_production: list[MonthlyProductionPoint]
    management_summary: list[ManagementSummaryRow]
