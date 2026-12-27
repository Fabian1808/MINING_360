from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.digital_twin import ContractRead, MaterialRead, ProjectRead
from app.schemas.kpi import KpiRead, KpiStatus


class UnitRead(BaseModel):
    code: str
    name: str
    commodity: str
    mining_method: str
    country: str
    region: str | None = None
    status: str


class DataBanner(BaseModel):
    classification: str
    classification_label: str
    message: str
    as_of: str
    period_label: str


class StatusCounts(BaseModel):
    en_plan: int = 0
    alerta: int = 0
    critico: int = 0
    sin_datos: int = 0


class ExecutiveSummary(BaseModel):
    kpi_total: int
    by_status: StatusCounts
    domains_with_data: int
    domains_total: int
    areas_total: int


class BudgetLineRead(BaseModel):
    code: str
    name: str
    area_code: str
    category: Literal["OPEX", "CAPEX"]
    approved: float
    committed: float
    executed: float
    available: float
    execution_pct: float
    committed_pct: float
    currency: str


class BudgetTotalRead(BaseModel):
    category: Literal["OPEX", "CAPEX"]
    approved: float
    committed: float
    executed: float
    available: float
    execution_pct: float
    committed_pct: float


class DomainHealth(BaseModel):
    code: str
    name: str
    status: KpiStatus
    status_label: str
    kpi_count: int
    counts: StatusCounts
    top_issues: list[KpiRead] = Field(default_factory=list)


class ProjectSummary(BaseModel):
    total: int
    budget: float
    actual_cost: float
    weighted_spi: float | None = None
    weighted_cpi: float | None = None
    deviations_over_5pp: int


class ExecutiveOverview(BaseModel):
    as_of: str
    unit: UnitRead
    banner: DataBanner
    summary: ExecutiveSummary
    kpis: list[KpiRead]
    alerts: list[KpiRead]
    budget_totals: list[BudgetTotalRead]
    budget_lines: list[BudgetLineRead]
    domain_health: list[DomainHealth]
    project_summary: ProjectSummary
    projects: list[ProjectRead]
    critical_materials: list[MaterialRead]
    expiring_contracts: list[ContractRead]
