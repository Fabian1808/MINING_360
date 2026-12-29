"""Servicio de lectura del organigrama sintético de MINERA ANDES 360."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Area, Employee, Gerencia
from app.schemas.org_chart import (
    EmployeeNode,
    EmployeeRead,
    GerenciaSummary,
    OrgChartResponse,
)
from app.seed.content_org import EMPLOYEE_STATUS_LABELS


def status_label(status: str) -> str:
    return EMPLOYEE_STATUS_LABELS.get(status, status.replace("_", " ").capitalize())


def employee_read(
    employee: Employee,
    *,
    report_counts: dict[UUID, int] | None = None,
    manager: Employee | None = None,
) -> EmployeeRead:
    manager_obj = manager if manager is not None else employee.manager
    return EmployeeRead(
        code=employee.code,
        full_name=employee.full_name,
        position=employee.position,
        email=employee.email,
        gerencia_code=employee.gerencia_code,
        gerencia_name=employee.gerencia.name if employee.gerencia else employee.gerencia_code,
        area_code=employee.area_code,
        area_name=employee.area.name if employee.area else None,
        manager_code=manager_obj.code if manager_obj else None,
        manager_name=manager_obj.full_name if manager_obj else None,
        status=employee.status,
        status_label=status_label(employee.status),
        work_center=employee.work_center,
        hire_date=employee.hire_date.isoformat() if employee.hire_date else None,
        direct_reports_count=(report_counts or {}).get(employee.id, 0),
    )


def load_employees(db: Session) -> list[Employee]:
    return list(
        db.scalars(
            select(Employee)
            .options(
                joinedload(Employee.gerencia),
                joinedload(Employee.area),
                joinedload(Employee.manager),
            )
            .order_by(Employee.code)
        ).all()
    )


def build_org_chart(
    db: Session,
    *,
    gerencia_code: str | None = None,
    as_of: date,
    unit_code: str,
    unit_name: str,
) -> OrgChartResponse:
    gerencias = list(db.scalars(select(Gerencia).order_by(Gerencia.sort_order, Gerencia.code)).all())
    gerencia_by_code = {item.code: item for item in gerencias}
    if gerencia_code and gerencia_code not in gerencia_by_code:
        raise KeyError(gerencia_code)

    employees = load_employees(db)
    by_id = {item.id: item for item in employees}
    children_by_manager: dict[UUID | None, list[Employee]] = defaultdict(list)
    report_counts: dict[UUID, int] = defaultdict(int)
    for employee in employees:
        children_by_manager[employee.manager_id].append(employee)
        if employee.manager_id is not None:
            report_counts[employee.manager_id] += 1

    def build_node(employee: Employee) -> EmployeeNode:
        info = employee_read(employee, report_counts=report_counts, manager=by_id.get(employee.manager_id) if employee.manager_id else None)
        return EmployeeNode(
            **info.model_dump(),
            children=[build_node(child) for child in children_by_manager.get(employee.id, [])],
        )

    roots = [
        build_node(employee)
        for employee in children_by_manager.get(None, [])
        if gerencia_code is None or employee.gerencia_code == gerencia_code
    ]

    area_counts: dict[str, int] = defaultdict(int)
    for area_code, g_code in db.execute(select(Area.code, Area.gerencia_code)).all():
        if g_code:
            area_counts[g_code] += 1

    summaries: list[GerenciaSummary] = []
    for gerencia in gerencias:
        members = [item for item in employees if item.gerencia_code == gerencia.code]
        root = next(
            (item for item in children_by_manager.get(None, []) if item.gerencia_code == gerencia.code),
            None,
        )
        manager_read = (
            employee_read(root, report_counts=report_counts) if root is not None else None
        )
        summaries.append(
            GerenciaSummary(
                code=gerencia.code,
                name=gerencia.name,
                short_name=gerencia.short_name,
                description=gerencia.description,
                mission=gerencia.mission,
                headcount=len(members),
                active_headcount=sum(1 for item in members if item.status == "activo"),
                area_count=area_counts.get(gerencia.code, 0),
                manager=manager_read,
            )
        )

    total = len(employees)
    active = sum(1 for item in employees if item.status == "activo")
    return OrgChartResponse(
        as_of=as_of.isoformat(),
        unit_code=unit_code,
        unit_name=unit_name,
        total_employees=total,
        active_employees=active,
        total_gerencias=len(gerencias),
        selected_gerencia_code=gerencia_code,
        gerencias=summaries,
        roots=roots,
        banner=(
            "Estructura organizacional sintética de MINERA ANDES 360 para demostración. "
            "Los nombres, correos y cargos son ficticios y no corresponden a personas reales."
        ),
    )
