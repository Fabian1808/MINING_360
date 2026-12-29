from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.kpi import DatasetRef, KpiRead, KpiStatus
from app.schemas.org_chart import EmployeeRead
from app.schemas.organization import AreaBasic


class GerenciaSummaryTile(BaseModel):
    label: str
    value: str
    hint: str | None = None
    accent: str | None = None


class GerenciaChartSeries(BaseModel):
    name: str
    values: list[float | None] = Field(default_factory=list)
    unit: str | None = None


class GerenciaChartBlock(BaseModel):
    key: str
    title: str
    subtitle: str | None = None
    chart_type: Literal["line", "bar", "donut"]
    categories: list[str] = Field(default_factory=list)
    series: list[GerenciaChartSeries] = Field(default_factory=list)


class GerenciaTableColumn(BaseModel):
    key: str
    label: str
    align: Literal["left", "right"] = "left"


class GerenciaTableBlock(BaseModel):
    key: str
    title: str
    subtitle: str | None = None
    columns: list[GerenciaTableColumn] = Field(default_factory=list)
    rows: list[dict[str, str]] = Field(default_factory=list)


class GerenciaHeader(BaseModel):
    code: str
    name: str
    short_name: str
    description: str | None = None
    mission: str | None = None
    manager: EmployeeRead | None = None
    headcount: int
    active_headcount: int
    area_count: int


class GerenciaModuleBrief(BaseModel):
    code: str
    name: str
    short_name: str
    description: str | None = None
    mission: str | None = None
    sort_order: int
    headcount: int
    active_headcount: int
    area_count: int
    kpi_count: int
    status: KpiStatus
    status_label: str


class GerenciaListResponse(BaseModel):
    classification: Literal["synthetic_demo"]
    classification_label: str
    banner: str
    as_of: str
    unit_code: str
    unit_name: str
    modules: list[GerenciaModuleBrief]


class GerenciaModuleResponse(BaseModel):
    classification: Literal["synthetic_demo"]
    classification_label: str
    banner: str
    as_of: str
    unit_code: str
    unit_name: str
    gerencia: GerenciaHeader
    status: KpiStatus
    status_label: str
    summary: list[GerenciaSummaryTile] = Field(default_factory=list)
    kpis: list[KpiRead] = Field(default_factory=list)
    charts: list[GerenciaChartBlock] = Field(default_factory=list)
    tables: list[GerenciaTableBlock] = Field(default_factory=list)
    areas: list[AreaBasic] = Field(default_factory=list)
    datasets: list[DatasetRef] = Field(default_factory=list)
    meta: dict[str, Any] | None = None
