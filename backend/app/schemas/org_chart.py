from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class EmployeeRead(BaseModel):
    code: str
    full_name: str
    position: str
    email: str
    gerencia_code: str
    gerencia_name: str
    area_code: str | None = None
    area_name: str | None = None
    manager_code: str | None = None
    manager_name: str | None = None
    status: str
    status_label: str
    work_center: str
    hire_date: str | None = None
    direct_reports_count: int = 0


class EmployeeNode(EmployeeRead):
    children: list[EmployeeNode] = Field(default_factory=list)


class GerenciaSummary(BaseModel):
    code: str
    name: str
    short_name: str
    description: str | None = None
    mission: str | None = None
    headcount: int
    active_headcount: int
    area_count: int
    manager: EmployeeRead | None = None


class OrgChartResponse(BaseModel):
    classification: Literal["synthetic_demo"] = "synthetic_demo"
    classification_label: str = "Datos sintéticos de demostración"
    as_of: str
    unit_code: str
    unit_name: str
    total_employees: int
    active_employees: int
    total_gerencias: int
    selected_gerencia_code: str | None = None
    gerencias: list[GerenciaSummary]
    roots: list[EmployeeNode]
    banner: str


class EmployeeListResponse(BaseModel):
    classification: Literal["synthetic_demo"] = "synthetic_demo"
    classification_label: str = "Datos sintéticos de demostración"
    total: int
    filtered_total: int
    limit: int
    offset: int
    items: list[EmployeeRead]


class EmployeeDetailResponse(BaseModel):
    classification: Literal["synthetic_demo"] = "synthetic_demo"
    classification_label: str = "Datos sintéticos de demostración"
    employee: EmployeeRead
    manager: EmployeeRead | None = None
    direct_reports: list[EmployeeRead]


EmployeeNode.model_rebuild()
