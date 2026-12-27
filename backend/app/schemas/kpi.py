from typing import Literal

from pydantic import BaseModel

KpiStatus = Literal["en_plan", "alerta", "critico", "sin_datos"]


class DatasetRef(BaseModel):
    code: str
    name: str
    classification: Literal["public_real", "authorized_business", "synthetic_demo", "simulated_scenario"]
    classification_label: str
    institution: str
    source_name: str
    source_url: str | None = None
    period_covered: str | None = None
    quality_note: str | None = None
    license: str | None = None


class KpiRead(BaseModel):
    code: str
    name: str
    description: str | None = None
    domain_code: str
    domain_name: str
    unit: str | None = None
    period_label: str | None = None
    value: float | None = None
    target_value: float | None = None
    assessment_mode: str
    status: KpiStatus
    status_label: str
    status_reason: str
    attainment_pct: float | None = None
    area_code: str | None = None
    area_name: str | None = None
    installation_code: str | None = None
    dataset: DatasetRef | None = None
    is_executive: bool = False
    sort_order: int = 0
