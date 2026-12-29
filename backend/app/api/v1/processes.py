from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select

from app.api.deps import DbSession, require_permission
from app.models import Area, Installation, MiningUnit, ProcessFlow, ProcessStage, User
from app.schemas.processes import (
    FlowRead,
    StageRead,
    TransversalFlowRead,
    ValueChainResponse,
)
from app.services.org_service import demo_as_of

ProcessesReader = Annotated[User, Depends(require_permission("processes:read"))]

router = APIRouter(prefix="/processes", tags=["Cadena de valor y procesos"])


@router.get("/value-chain", response_model=ValueChainResponse)
def value_chain(db: DbSession, _user: ProcessesReader) -> ValueChainResponse:
    unit = db.scalar(select(MiningUnit).limit(1))
    if unit is None:
        raise HTTPException(status_code=503, detail="La unidad minera no está inicializada.")

    stages = db.scalars(select(ProcessStage).order_by(ProcessStage.sequence)).all()

    areas = db.scalars(select(Area)).all()
    area_names = {a.id: a.name for a in areas}
    area_codes = {a.id: a.code for a in areas}
    area_gerencias = {a.id: a.gerencia_code for a in areas}
    inst_codes = {i.id: i.code for i in db.scalars(select(Installation)).all()}
    stage_codes = {s.id: s.code for s in stages}

    flows_db = db.scalars(select(ProcessFlow).order_by(ProcessFlow.sort_order)).all()
    flows: list[FlowRead] = []
    transversal: list[TransversalFlowRead] = []
    for flow in flows_db:
        if flow.from_stage_id and flow.to_stage_id and flow.from_stage_id in stage_codes and flow.to_stage_id in stage_codes:
            flows.append(
                FlowRead(
                    flow_type=flow.flow_type,
                    from_stage_code=stage_codes[flow.from_stage_id],
                    to_stage_code=stage_codes[flow.to_stage_id],
                    label=flow.label,
                    description=flow.description,
                )
            )
        elif flow.from_stage_id is None and flow.to_stage_id is None:
            transversal.append(
                TransversalFlowRead(
                    flow_type=flow.flow_type,
                    actor_name=flow.actor_name,
                    label=flow.label,
                    description=flow.description,
                )
            )

    return ValueChainResponse(
        as_of=demo_as_of().isoformat(),
        unit_name=unit.name,
        commodity=unit.primary_commodity,
        mining_method=unit.mining_method,
        banner=(
            "Cadena de valor adaptada a cobre porfídico, tajo abierto y planta concentradora. "
            "Unidad minera sintética de demostración."
        ),
        stages=[
            StageRead(
                code=stage.code,
                name=stage.name,
                sequence=stage.sequence,
                short_description=stage.short_description,
                area_code=area_codes.get(stage.area_id, ""),
                area_name=area_names.get(stage.area_id, "Área no disponible"),
                gerencia_code=area_gerencias.get(stage.area_id),
                installation_code=inst_codes.get(stage.installation_id) if stage.installation_id else None,
                inputs=list(stage.inputs),
                outputs=list(stage.outputs),
                resources=list(stage.resources),
                processes=list(stage.processes),
                systems=list(stage.systems),
                dependencies=list(stage.dependencies),
                risks=list(stage.risks),
                cost_driver=stage.cost_driver,
            )
            for stage in stages
        ],
        flows=flows,
        transversal_flows=transversal,
    )
