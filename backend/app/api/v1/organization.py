from __future__ import annotations

import unicodedata
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select

from app.api.deps import DbSession, require_permission
from app.models import Employee, MiningUnit, User
from app.schemas.org_chart import (
    EmployeeDetailResponse,
    EmployeeListResponse,
    EmployeeNode,
    OrgChartResponse,
)
from app.services.org_chart_service import (
    build_org_chart,
    employee_read,
    load_employees,
)
from app.services.org_service import demo_as_of

OrganizationReader = Annotated[User, Depends(require_permission("organization:read"))]

router = APIRouter(prefix="/organization", tags=["Organización y organigrama"])


def _norm(value: str) -> str:
    normalized = unicodedata.normalize("NFD", value)
    return "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn").lower().strip()


def _unit_identity(db: DbSession) -> tuple[str, str, str]:
    unit = db.scalar(select(MiningUnit).order_by(MiningUnit.code).limit(1))
    if unit is None:
        raise HTTPException(status_code=503, detail="La unidad minera no está inicializada.")
    company = unit.company if unit.company else None
    return unit.code, unit.name, company.name if company else ""


@router.get("/org-chart", response_model=OrgChartResponse)
def org_chart(
    db: DbSession,
    _user: OrganizationReader,
    gerencia_code: str | None = Query(default=None, max_length=20),
) -> OrgChartResponse:
    unit_code, unit_name, _company_name = _unit_identity(db)
    try:
        return build_org_chart(
            db,
            gerencia_code=gerencia_code,
            as_of=demo_as_of(),
            unit_code=unit_code,
            unit_name=unit_name,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Gerencia no encontrada.") from exc


@router.get("/employees", response_model=EmployeeListResponse)
def employees(
    db: DbSession,
    _user: OrganizationReader,
    q: str | None = Query(default=None, min_length=2, max_length=100),
    gerencia_code: str | None = Query(default=None, max_length=20),
    area_code: str | None = Query(default=None, max_length=30),
    status: str | None = Query(default=None, max_length=24),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> EmployeeListResponse:
    all_employees = load_employees(db)
    report_counts: dict = {}
    for item in all_employees:
        if item.manager_id is not None:
            report_counts[item.manager_id] = report_counts.get(item.manager_id, 0) + 1

    term = _norm(q) if q else None
    matched: list[Employee] = []
    for item in all_employees:
        if gerencia_code and item.gerencia_code != gerencia_code:
            continue
        if area_code and item.area_code != area_code:
            continue
        if status and item.status != status:
            continue
        if term:
            haystack = _norm(
                " ".join(
                    filter(
                        None,
                        [
                            item.code,
                            item.full_name,
                            item.position,
                            item.email,
                            item.work_center,
                            item.area_code,
                            item.area.name if item.area else None,
                            item.gerencia_code,
                            item.gerencia.name if item.gerencia else None,
                        ],
                    )
                )
            )
            if term not in haystack:
                continue
        matched.append(item)

    items = [
        employee_read(
            item,
            report_counts=report_counts,
            manager=item.manager,
        )
        for item in matched[offset : offset + limit]
    ]
    return EmployeeListResponse(
        total=len(all_employees),
        filtered_total=len(matched),
        limit=limit,
        offset=offset,
        items=items,
    )


@router.get("/employees/{code}", response_model=EmployeeDetailResponse)
def employee_detail(code: str, db: DbSession, _user: OrganizationReader) -> EmployeeDetailResponse:
    all_employees = load_employees(db)
    employee = next((item for item in all_employees if item.code == code), None)
    if employee is None:
        raise HTTPException(status_code=404, detail="Colaborador no encontrado.")
    report_counts: dict = {}
    for item in all_employees:
        if item.manager_id is not None:
            report_counts[item.manager_id] = report_counts.get(item.manager_id, 0) + 1
    direct_reports = [
        employee_read(item, report_counts=report_counts, manager=item.manager)
        for item in all_employees
        if item.manager_id == employee.id
    ]
    return EmployeeDetailResponse(
        employee=employee_read(employee, report_counts=report_counts, manager=employee.manager),
        manager=(
            employee_read(employee.manager, report_counts=report_counts, manager=employee.manager.manager)
            if employee.manager
            else None
        ),
        direct_reports=direct_reports,
    )
