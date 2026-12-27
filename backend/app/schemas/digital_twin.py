from typing import Literal

from pydantic import BaseModel

from app.schemas.kpi import DatasetRef, KpiRead


class LayerRead(BaseModel):
    code: str
    name: str
    kind: Literal["physical", "insight"]
    color: str
    description: str | None = None
    sort_order: int = 0


class InstallationSummary(BaseModel):
    code: str
    name: str
    description: str | None = None
    installation_type: str
    model_key: str
    area_code: str
    area_name: str
    local_x: float
    local_y: float
    local_z: float
    rotation_y: float
    scale: float
    layers: list[str]
    status: str
    status_label: str
    status_kind: Literal["en_plan", "alerta", "critico", "sin_datos"]


class AssetRead(BaseModel):
    code: str
    name: str
    asset_type: str
    status: str
    status_label: str
    criticality: str
    availability_pct: float | None = None
    operating_hours_ytd: float | None = None
    maintenance_cost_ytd: float | None = None
    mtbf_hours: float | None = None
    mttr_hours: float | None = None
    dataset: DatasetRef | None = None


class MaterialRead(BaseModel):
    code: str
    name: str
    category: str
    unit: str
    stock_quantity: float
    reorder_point: float
    unit_cost: float
    lead_time_days: int
    criticality: str
    is_critical: bool
    stock_status: Literal["bajo_minimo", "en_riesgo", "normal"]
    stock_status_label: str
    stock_cover_ratio: float | None = None


class ContractRead(BaseModel):
    code: str
    name: str
    supplier_name: str
    category: str
    amount: float
    currency: str
    start_date: str
    end_date: str
    status: str
    days_to_expiry: int
    expiry_status: Literal["vencido", "por_vencer", "vigente"]
    expiry_label: str


class ProjectRead(BaseModel):
    code: str
    name: str
    description: str | None = None
    status: str
    budget: float
    actual_cost: float
    planned_progress_pct: float
    actual_progress_pct: float
    schedule_variance_pp: float
    spi: float | None = None
    cpi: float | None = None
    planned_start: str
    planned_end: str


class IncidentRead(BaseModel):
    code: str
    incident_date: str
    incident_type: str
    incident_type_label: str
    severity: str
    description: str
    status: str


class InstallationDetail(BaseModel):
    installation: InstallationSummary
    area_code: str
    area_name: str
    area_domain_code: str
    layers: list[LayerRead]
    kpis: list[KpiRead]
    assets: list[AssetRead]
    materials: list[MaterialRead]
    contracts: list[ContractRead]
    projects: list[ProjectRead]
    incidents: list[IncidentRead]
    datasets: list[DatasetRef]
    data_available: bool
    availability_note: str


class CameraHome(BaseModel):
    position: list[float]
    target: list[float]
    fov: float


class SceneResponse(BaseModel):
    scene_code: str
    scene_name: str
    unit_code: str
    unit_name: str
    commodity: str
    mining_method: str
    as_of: str
    data_banner: str
    camera_home: CameraHome
    layers: list[LayerRead]
    installations: list[InstallationSummary]
