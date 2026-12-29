from pydantic import BaseModel


class StageRead(BaseModel):
    code: str
    name: str
    sequence: int
    short_description: str
    area_code: str
    area_name: str
    gerencia_code: str | None = None
    installation_code: str | None = None
    inputs: list[str]
    outputs: list[str]
    resources: list[str]
    processes: list[str]
    systems: list[str]
    dependencies: list[str]
    risks: list[str]
    cost_driver: str | None = None


class FlowRead(BaseModel):
    flow_type: str
    from_stage_code: str
    to_stage_code: str
    label: str
    description: str | None = None


class TransversalFlowRead(BaseModel):
    flow_type: str
    actor_name: str | None = None
    label: str
    description: str | None = None


class ValueChainResponse(BaseModel):
    as_of: str
    unit_name: str
    commodity: str
    mining_method: str
    banner: str
    stages: list[StageRead]
    flows: list[FlowRead]
    transversal_flows: list[TransversalFlowRead]
