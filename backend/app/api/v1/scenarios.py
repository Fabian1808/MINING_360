from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.deps import DbSession, require_permission
from app.models import (
    AuditEvent,
    DataClassification,
    DataSource,
    Dataset,
    KpiDefinition,
    Scenario,
    ScenarioKpi,
    ScenarioStatus,
    User,
)
from app.services.kpi_service import _evaluate, get_latest_observations
from app.services.org_service import demo_as_of

ScenariosReader = Annotated[User, Depends(require_permission("scenarios:read"))]
ScenariosWriter = Annotated[User, Depends(require_permission("scenarios:write"))]
ScenariosApprover = Annotated[User, Depends(require_permission("scenarios:approve"))]

router = APIRouter(prefix="/scenarios", tags=["Escenarios simulados"])


class ScenarioKpiInput(BaseModel):
    kpi_code: str = Field(min_length=2, max_length=40)
    simulated_value: float
    notes: str | None = Field(default=None, max_length=400)


class ScenarioCreateRequest(BaseModel):
    code: str = Field(min_length=3, max_length=40, pattern=r"^[A-Z0-9][A-Z0-9_-]*$")
    name: str = Field(min_length=3, max_length=180)
    description: str | None = Field(default=None, max_length=1000)
    assumptions: dict[str, Any] = Field(default_factory=dict)
    kpis: list[ScenarioKpiInput] = Field(min_length=1, max_length=40)


class ScenarioDecisionRequest(BaseModel):
    decision: Literal["approve", "reject"]
    note: str = Field(default="", max_length=500)


def _serialize_scenario_kpi(
    row: ScenarioKpi,
    definition: KpiDefinition,
    target_override: float | None = None,
) -> dict[str, Any]:
    base_val = float(row.baseline_value) if row.baseline_value is not None else None
    sim_val = float(row.simulated_value)
    target = target_override if target_override is not None else (
        float(definition.target_value) if definition.target_value is not None else None
    )
    base_status, base_label, base_att, _ = _evaluate(definition, base_val, target)
    sim_status, sim_label, sim_att, sim_reason = _evaluate(definition, sim_val, target)
    return {
        "kpi_code": definition.code,
        "kpi_name": definition.name,
        "unit": definition.unit,
        "target_value": target,
        "baseline_value": base_val,
        "baseline_status": base_status,
        "baseline_status_label": base_label,
        "baseline_attainment_pct": base_att,
        "simulated_value": sim_val,
        "simulated_status": sim_status,
        "simulated_status_label": sim_label,
        "simulated_attainment_pct": sim_att,
        "simulated_reason": sim_reason,
        "delta_abs": float(row.delta_abs) if row.delta_abs is not None else None,
        "delta_pct": float(row.delta_pct) if row.delta_pct is not None else None,
        "notes": row.notes,
    }


def _serialize_scenario(
    scenario: Scenario,
    kpi_defs: dict[str, KpiDefinition] | None = None,
    include_kpis: bool = False,
    dataset_codes: dict[str, str] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "code": scenario.code,
        "name": scenario.name,
        "description": scenario.description,
        "base_period": scenario.base_period,
        "classification": "simulated_scenario",
        "classification_label": "Escenario simulado",
        "status": scenario.status.value if hasattr(scenario.status, "value") else str(scenario.status),
        "assumptions": scenario.assumptions or {},
        "created_by_email": scenario.created_by_email,
        "approved_by_email": scenario.approved_by_email,
        "decision_note": scenario.decision_note,
        "decided_at": scenario.decided_at.isoformat() if scenario.decided_at else None,
        "created_at": scenario.created_at.isoformat() if scenario.created_at else None,
        "dataset_code": (
            dataset_codes.get(str(scenario.dataset_id))
            if (scenario.dataset_id and dataset_codes)
            else None
        ),
        "kpi_count": len(scenario.kpis),
    }
    if include_kpis and kpi_defs is not None:
        payload["kpis"] = [
            _serialize_scenario_kpi(item, kpi_defs[str(item.kpi_id)])
            for item in scenario.kpis
            if str(item.kpi_id) in kpi_defs
        ]
    return payload


@router.get("")
def list_scenarios(db: DbSession, _user: ScenariosReader) -> dict[str, Any]:
    scenarios = (
        db.scalars(
            select(Scenario)
            .options(selectinload(Scenario.kpis))
            .order_by(Scenario.created_at.desc())
        )
        .unique()
        .all()
    )
    kpi_defs = {str(k.id): k for k in db.scalars(select(KpiDefinition)).all()}
    ds_codes = {str(d.id): d.code for d in db.scalars(select(Dataset)).all()}
    return {
        "items": [_serialize_scenario(s, kpi_defs, include_kpis=True, dataset_codes=ds_codes) for s in scenarios],
        "available_kpis": [
            {
                "code": k.code,
                "name": k.name,
                "unit": k.unit,
                "target_value": float(k.target_value) if k.target_value is not None else None,
                "is_executive": k.is_executive,
            }
            for k in sorted(kpi_defs.values(), key=lambda x: (not x.is_executive, x.sort_order, x.code))
        ],
    }


@router.get("/{code}")
def get_scenario(code: str, db: DbSession, _user: ScenariosReader) -> dict[str, Any]:
    scenario = db.scalar(
        select(Scenario).where(Scenario.code == code).options(selectinload(Scenario.kpis))
    )
    if scenario is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Escenario no encontrado.")
    kpi_defs = {str(k.id): k for k in db.scalars(select(KpiDefinition)).all()}
    ds_codes = {str(d.id): d.code for d in db.scalars(select(Dataset)).all()}
    return _serialize_scenario(scenario, kpi_defs, include_kpis=True, dataset_codes=ds_codes)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_scenario(body: ScenarioCreateRequest, db: DbSession, user: ScenariosWriter) -> dict[str, Any]:
    if db.scalar(select(Scenario).where(Scenario.code == body.code)) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe un escenario con código '{body.code}'.",
        )
    defs_by_code = {k.code: k for k in db.scalars(select(KpiDefinition)).all()}
    latest_obs = get_latest_observations(db)

    seen: set[str] = set()
    rows: list[ScenarioKpi] = []
    for entry in body.kpis:
        if entry.kpi_code in seen:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"KPI duplicado en escenario: '{entry.kpi_code}'.",
            )
        seen.add(entry.kpi_code)
        kpi_def = defs_by_code.get(entry.kpi_code)
        if kpi_def is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"KPI '{entry.kpi_code}' no existe.",
            )
        obs = latest_obs.get(str(kpi_def.id))
        baseline = float(obs.value) if (obs is not None and obs.value is not None) else None
        delta_abs = round(entry.simulated_value - baseline, 4) if baseline is not None else None
        delta_pct = (
            round(((entry.simulated_value - baseline) / baseline) * 100, 2)
            if (baseline is not None and baseline != 0)
            else None
        )
        rows.append(
            ScenarioKpi(
                kpi_id=kpi_def.id,
                baseline_value=baseline,
                simulated_value=entry.simulated_value,
                delta_abs=delta_abs,
                delta_pct=delta_pct,
                notes=entry.notes,
            )
        )

    scenario = Scenario(
        code=body.code,
        name=body.name,
        description=body.description,
        base_period=demo_as_of(),
        status=ScenarioStatus.BORRADOR,
        assumptions=body.assumptions,
        created_by_id=user.id,
        created_by_email=user.email,
        kpis=rows,
    )
    db.add(scenario)
    db.add(
        AuditEvent(
            actor_id=user.id,
            actor_email=user.email,
            action="scenario.create",
            entity_type="scenario",
            entity_id=body.code,
            details={"kpi_count": len(rows)},
        )
    )
    db.commit()
    db.refresh(scenario)
    kpi_defs_by_id = {str(k.id): k for k in defs_by_code.values()}
    return _serialize_scenario(scenario, kpi_defs_by_id, include_kpis=True)


@router.post("/{code}/submit")
def submit_scenario(code: str, db: DbSession, user: ScenariosWriter) -> dict[str, Any]:
    scenario = db.scalar(
        select(Scenario).where(Scenario.code == code).options(selectinload(Scenario.kpis))
    )
    if scenario is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Escenario no encontrado.")
    if scenario.status != ScenarioStatus.BORRADOR:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Solo se pueden enviar a revisión escenarios en estado 'borrador'.",
        )
    scenario.status = ScenarioStatus.EN_REVISION
    db.add(
        AuditEvent(
            actor_id=user.id,
            actor_email=user.email,
            action="scenario.submit",
            entity_type="scenario",
            entity_id=code,
            details={},
        )
    )
    db.commit()
    kpi_defs = {str(k.id): k for k in db.scalars(select(KpiDefinition)).all()}
    ds_codes = {str(d.id): d.code for d in db.scalars(select(Dataset)).all()}
    return _serialize_scenario(scenario, kpi_defs, include_kpis=True, dataset_codes=ds_codes)


@router.post("/{code}/decision")
def decide_scenario(
    code: str,
    body: ScenarioDecisionRequest,
    db: DbSession,
    user: ScenariosApprover,
) -> dict[str, Any]:
    scenario = db.scalar(
        select(Scenario).where(Scenario.code == code).options(selectinload(Scenario.kpis))
    )
    if scenario is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Escenario no encontrado.")
    if scenario.status != ScenarioStatus.EN_REVISION:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El escenario debe estar en estado 'en_revision' para decidir.",
        )
    scenario.status = (
        ScenarioStatus.APROBADO if body.decision == "approve" else ScenarioStatus.RECHAZADO
    )
    scenario.approved_by_id = user.id
    scenario.approved_by_email = user.email
    scenario.decision_note = body.note.strip() or None
    scenario.decided_at = datetime.now(UTC)

    # Al aprobar, registrar dataset `simulated_scenario` en el catálogo de gobernanza.
    if body.decision == "approve" and scenario.dataset_id is None:
        source = db.scalar(select(DataSource).where(DataSource.code == "SRC-DEMO"))
        if source is not None:
            ds_code = f"DS-SIM-{scenario.code}"[:60]
            existing_ds = db.scalar(select(Dataset).where(Dataset.code == ds_code))
            if existing_ds is None:
                existing_ds = Dataset(
                    code=ds_code,
                    source_id=source.id,
                    name=f"Escenario simulado: {scenario.name}",
                    description=scenario.description or "Escenario aprobado para planificación comparativa.",
                    classification=DataClassification.SIMULATED_SCENARIO,
                    institution="MINING 360 (motor de escenarios)",
                    period_covered=scenario.base_period,
                    transformations="Comparativa contra última observación histórica sin mezclar datasets.",
                    quality_note=(
                        "Escenario simulado aprobado por dirección. "
                        "Nunca se mezcla con observaciones históricas ni ejecutivas."
                    ),
                    license="Uso interno de planificación",
                )
                db.add(existing_ds)
                db.flush()
            scenario.dataset_id = existing_ds.id

    db.add(
        AuditEvent(
            actor_id=user.id,
            actor_email=user.email,
            action=f"scenario.{body.decision}",
            entity_type="scenario",
            entity_id=code,
            details={"note": scenario.decision_note, "dataset_materialized": bool(scenario.dataset_id)},
        )
    )
    db.commit()
    kpi_defs = {str(k.id): k for k in db.scalars(select(KpiDefinition)).all()}
    ds_codes = {str(d.id): d.code for d in db.scalars(select(Dataset)).all()}
    return _serialize_scenario(scenario, kpi_defs, include_kpis=True, dataset_codes=ds_codes)


@router.delete("/{code}", status_code=status.HTTP_200_OK)
def delete_scenario(code: str, db: DbSession, user: ScenariosWriter) -> dict[str, str]:
    scenario = db.scalar(select(Scenario).where(Scenario.code == code))
    if scenario is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Escenario no encontrado.")
    if scenario.status == ScenarioStatus.APROBADO:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se pueden eliminar escenarios aprobados.",
        )
    db.delete(scenario)
    db.add(
        AuditEvent(
            actor_id=user.id,
            actor_email=user.email,
            action="scenario.delete",
            entity_type="scenario",
            entity_id=code,
            details={},
        )
    )
    db.commit()
    return {"deleted": code}
