from pydantic import BaseModel, Field

from app.schemas.digital_twin import (
    AssetRead,
    ContractRead,
    IncidentRead,
    InstallationSummary,
    MaterialRead,
    ProjectRead,
)
from app.schemas.executive import BudgetLineRead
from app.schemas.kpi import DatasetRef, KpiRead, KpiStatus


class AreaBasic(BaseModel):
    code: str
    name: str
    domain_code: str
    domain_name: str
    parent_code: str | None = None
    owner_role: str | None = None
    description: str | None = None


class AreaNode(AreaBasic):
    status: KpiStatus
    status_label: str
    kpi_count: int
    has_data: bool
    children: list["AreaNode"] = Field(default_factory=list)


class DomainInventario(BaseModel):
    code: str
    name: str
    description: str | None = None
    status: KpiStatus
    status_label: str
    area_count: int
    areas: list[AreaNode]


class AreaInventoryResponse(BaseModel):
    total_areas: int
    total_domains: int
    domains: list[DomainInventario]


class ProcessStageBrief(BaseModel):
    code: str
    name: str
    sequence: int


class AreaDetailResponse(BaseModel):
    area: AreaBasic
    path: list[AreaBasic]
    status: KpiStatus
    status_label: str
    children: list[AreaNode]
    kpis: list[KpiRead]
    budget_lines: list[BudgetLineRead]
    installations: list[InstallationSummary]
    assets: list[AssetRead]
    materials: list[MaterialRead]
    contracts: list[ContractRead]
    projects: list[ProjectRead]
    incidents: list[IncidentRead]
    process_stages: list[ProcessStageBrief]
    datasets: list[DatasetRef]
