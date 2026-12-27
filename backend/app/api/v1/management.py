from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.deps import DbSession, require_permission
from app.models import (
    AuditEvent,
    ChangeRequest,
    ChangeRequestStatus,
    Contract,
    KpiDefinition,
    Project,
    User,
)

ManagementReader = Annotated[User, Depends(require_permission("management:read"))]
ManagementProposer = Annotated[User, Depends(require_permission("management:propose"))]
ManagementApprover = Annotated[User, Depends(require_permission("management:approve"))]
AuditReader = Annotated[User, Depends(require_permission("audit:read"))]

router = APIRouter(prefix="/management", tags=["Gestión y aprobaciones"])

ALLOWED_PROJECT_STATUSES = {"planificado", "en_ejecucion", "en_riesgo", "pausado", "completado"}
ALLOWED_CONTRACT_STATUSES = {"vigente", "por_vencer", "en_renovacion", "cerrado", "vencido"}


class ChangeRequestCreate(BaseModel):
    entity_type: Literal["kpi_target", "project_status", "contract_status"]
    entity_code: str = Field(min_length=2, max_length=60)
    title: str = Field(min_length=3, max_length=180)
    justification: str = Field(min_length=5, max_length=1000)
    proposed_changes: dict[str, Any]


class ChangeRequestReview(BaseModel):
    decision: Literal["approve", "reject"]
    note: str = Field(default="", max_length=500)


def _serialize_request(cr: ChangeRequest) -> dict[str, Any]:
    return {
        "code": cr.code,
        "entity_type": cr.entity_type,
        "entity_code": cr.entity_code,
        "title": cr.title,
        "justification": cr.justification,
        "current_snapshot": cr.current_snapshot or {},
        "proposed_changes": cr.proposed_changes or {},
        "status": cr.status.value if hasattr(cr.status, "value") else str(cr.status),
        "requested_by_email": cr.requested_by_email,
        "reviewed_by_email": cr.reviewed_by_email,
        "review_note": cr.review_note,
        "created_at": cr.created_at.isoformat() if cr.created_at else None,
        "reviewed_at": cr.reviewed_at.isoformat() if cr.reviewed_at else None,
    }


def _snapshot_and_validate(
    db: DbSession,
    entity_type: str,
    entity_code: str,
    proposed: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    if entity_type == "kpi_target":
        kpi = db.scalar(select(KpiDefinition).where(KpiDefinition.code == entity_code))
        if kpi is None:
            raise HTTPException(status_code=404, detail=f"KPI '{entity_code}' no encontrado.")
        if "target_value" not in proposed:
            raise HTTPException(status_code=422, detail="Debe incluir 'target_value'.")
        try:
            new_target = float(proposed["target_value"])
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail="'target_value' debe ser numérico.") from exc
        current = {"target_value": float(kpi.target_value) if kpi.target_value is not None else None}
        return current, {"target_value": new_target}

    if entity_type == "project_status":
        project = db.scalar(select(Project).where(Project.code == entity_code))
        if project is None:
            raise HTTPException(status_code=404, detail=f"Proyecto '{entity_code}' no encontrado.")
        cleaned: dict[str, Any] = {}
        if "status" in proposed:
            status_val = str(proposed["status"]).strip()
            if status_val not in ALLOWED_PROJECT_STATUSES:
                raise HTTPException(
                    status_code=422,
                    detail=f"Estado de proyecto inválido. Permitidos: {sorted(ALLOWED_PROJECT_STATUSES)}.",
                )
            cleaned["status"] = status_val
        if "actual_progress_pct" in proposed:
            try:
                pct = float(proposed["actual_progress_pct"])
            except (TypeError, ValueError) as exc:
                raise HTTPException(status_code=422, detail="'actual_progress_pct' debe ser numérico.") from exc
            if pct < 0 or pct > 100:
                raise HTTPException(status_code=422, detail="'actual_progress_pct' debe estar entre 0 y 100.")
            cleaned["actual_progress_pct"] = round(pct, 2)
        if not cleaned:
            raise HTTPException(
                status_code=422,
                detail="Debe incluir 'status' o 'actual_progress_pct'.",
            )
        current = {
            "status": project.status,
            "actual_progress_pct": float(project.actual_progress_pct),
        }
        return current, cleaned

    contract = db.scalar(select(Contract).where(Contract.code == entity_code))
    if contract is None:
        raise HTTPException(status_code=404, detail=f"Contrato '{entity_code}' no encontrado.")
    if "status" not in proposed:
        raise HTTPException(status_code=422, detail="Debe incluir 'status'.")
    status_val = str(proposed["status"]).strip()
    if status_val not in ALLOWED_CONTRACT_STATUSES:
        raise HTTPException(
            status_code=422,
            detail=f"Estado de contrato inválido. Permitidos: {sorted(ALLOWED_CONTRACT_STATUSES)}.",
        )
    return {"status": contract.status}, {"status": status_val}


def _apply_change(db: DbSession, cr: ChangeRequest) -> None:
    changes = cr.proposed_changes or {}
    if cr.entity_type == "kpi_target":
        kpi = db.scalar(select(KpiDefinition).where(KpiDefinition.code == cr.entity_code))
        if kpi is None:
            raise HTTPException(status_code=404, detail="KPI objetivo ya no existe.")
        kpi.target_value = changes["target_value"]
    elif cr.entity_type == "project_status":
        project = db.scalar(select(Project).where(Project.code == cr.entity_code))
        if project is None:
            raise HTTPException(status_code=404, detail="Proyecto objetivo ya no existe.")
        if "status" in changes:
            project.status = changes["status"]
        if "actual_progress_pct" in changes:
            project.actual_progress_pct = changes["actual_progress_pct"]
    elif cr.entity_type == "contract_status":
        contract = db.scalar(select(Contract).where(Contract.code == cr.entity_code))
        if contract is None:
            raise HTTPException(status_code=404, detail="Contrato objetivo ya no existe.")
        contract.status = changes["status"]


@router.get("/change-requests")
def list_change_requests(db: DbSession, _user: ManagementReader) -> dict[str, Any]:
    rows = db.scalars(select(ChangeRequest).order_by(ChangeRequest.created_at.desc())).all()
    return {"items": [_serialize_request(row) for row in rows]}


@router.post("/change-requests", status_code=status.HTTP_201_CREATED)
def create_change_request(
    body: ChangeRequestCreate,
    db: DbSession,
    user: ManagementProposer,
) -> dict[str, Any]:
    current_snapshot, cleaned = _snapshot_and_validate(
        db, body.entity_type, body.entity_code, body.proposed_changes
    )
    code = f"CR-{uuid.uuid4().hex[:8].upper()}"
    cr = ChangeRequest(
        code=code,
        entity_type=body.entity_type,
        entity_code=body.entity_code,
        title=body.title.strip(),
        justification=body.justification.strip(),
        current_snapshot=current_snapshot,
        proposed_changes=cleaned,
        status=ChangeRequestStatus.PENDIENTE,
        requested_by_id=user.id,
        requested_by_email=user.email,
    )
    db.add(cr)
    db.add(
        AuditEvent(
            actor_id=user.id,
            actor_email=user.email,
            action="change_request.create",
            entity_type=body.entity_type,
            entity_id=body.entity_code,
            details={"request_code": code, "proposed_changes": cleaned},
        )
    )
    db.commit()
    db.refresh(cr)
    return _serialize_request(cr)


@router.post("/change-requests/{code}/review")
def review_change_request(
    code: str,
    body: ChangeRequestReview,
    db: DbSession,
    user: ManagementApprover,
) -> dict[str, Any]:
    cr = db.scalar(select(ChangeRequest).where(ChangeRequest.code == code))
    if cr is None:
        raise HTTPException(status_code=404, detail="Solicitud de cambio no encontrada.")
    if cr.status != ChangeRequestStatus.PENDIENTE:
        raise HTTPException(status_code=409, detail="Esta solicitud ya fue revisada.")

    if body.decision == "approve":
        _apply_change(db, cr)
        cr.status = ChangeRequestStatus.APROBADO
    else:
        cr.status = ChangeRequestStatus.RECHAZADO

    cr.reviewed_by_id = user.id
    cr.reviewed_by_email = user.email
    cr.review_note = body.note.strip() or None
    cr.reviewed_at = datetime.now(UTC)

    db.add(
        AuditEvent(
            actor_id=user.id,
            actor_email=user.email,
            action=f"change_request.{body.decision}",
            entity_type=cr.entity_type,
            entity_id=cr.entity_code,
            details={
                "request_code": cr.code,
                "changes": cr.proposed_changes,
                "note": cr.review_note,
            },
        )
    )
    db.commit()
    db.refresh(cr)
    return _serialize_request(cr)


@router.get("/audit")
def list_audit_events(
    db: DbSession,
    _user: AuditReader,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    events = db.scalars(
        select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(limit)
    ).all()
    return {
        "items": [
            {
                "id": str(ev.id),
                "actor_email": ev.actor_email,
                "action": ev.action,
                "entity_type": ev.entity_type,
                "entity_id": ev.entity_id,
                "details": ev.details or {},
                "created_at": ev.created_at.isoformat() if ev.created_at else None,
            }
            for ev in events
        ]
    }
