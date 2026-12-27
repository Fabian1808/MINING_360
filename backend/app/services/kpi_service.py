from collections.abc import Iterable
from typing import Literal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import (
    Area,
    AssessmentMode,
    DataClassification,
    Dataset,
    Installation,
    KpiDefinition,
    KpiObservation,
)
from app.schemas.kpi import DatasetRef, KpiRead, KpiStatus

CLASSIFICATION_LABELS: dict[str, str] = {
    DataClassification.PUBLIC_REAL.value: "Dato público real",
    DataClassification.AUTHORIZED_BUSINESS.value: "Dato empresarial autorizado",
    DataClassification.SYNTHETIC_DEMO.value: "Dato sintético de demostración",
    DataClassification.SIMULATED_SCENARIO.value: "Escenario simulado",
}

STATUS_LABELS: dict[str, str] = {
    "en_plan": "En plan",
    "alerta": "Desviación moderada",
    "critico": "Desviación crítica",
    "sin_datos": "Sin datos",
}


def format_metric(value: float, unit: str | None) -> str:
    text = f"{value:,.1f}" if abs(value) < 1000 else f"{value:,.0f}"
    if unit == "%":
        return f"{text}%"
    if unit:
        return f"{text} {unit}"
    return text


def dataset_ref(dataset: Dataset | None) -> DatasetRef | None:
    if dataset is None:
        return None
    cls_value = (
        dataset.classification.value
        if isinstance(dataset.classification, DataClassification)
        else str(dataset.classification)
    )
    source = dataset.source
    return DatasetRef(
        code=dataset.code,
        name=dataset.name,
        classification=cls_value,  # type: ignore[arg-type]
        classification_label=CLASSIFICATION_LABELS.get(cls_value, cls_value),
        institution=dataset.institution,
        source_name=source.name if source else dataset.institution,
        source_url=dataset.source_url or (source.url if source else None),
        period_covered=dataset.period_covered,
        quality_note=dataset.quality_note,
        license=dataset.license,
    )


def _evaluate(
    definition: KpiDefinition,
    value: float | None,
    target: float | None,
) -> tuple[KpiStatus, str, float | None, str]:
    if value is None:
        return (
            "sin_datos",
            "Sin datos",
            None,
            "No existe una observación con valor para el periodo de corte.",
        )

    mode = definition.assessment_mode
    unit = definition.unit
    if mode == AssessmentMode.ABSOLUTE_UPPER:
        warning_max = float(definition.warning_max or 0)
        critical_max = float(definition.critical_max or 0)
        if value <= warning_max:
            status: KpiStatus = "en_plan"
        elif value <= critical_max:
            status = "alerta"
        else:
            status = "critico"
        reason = (
            f"Valor observado: {format_metric(value, unit)}. "
            f"Límite esperado ≤ {format_metric(warning_max, unit)}; "
            f"límite crítico ≤ {format_metric(critical_max, unit)}."
        )
        return status, STATUS_LABELS[status], None, reason

    meta = target if target is not None else definition.target_value
    if meta is None:
        return (
            "sin_datos",
            "Sin datos",
            None,
            "El indicador no tiene meta configurada; no se puede evaluar.",
        )
    meta_f = float(meta)
    if mode == AssessmentMode.HIGHER_IS_BETTER:
        ratio = (value / meta_f) if meta_f != 0 else None
    else:
        ratio = (meta_f / value) if value > 0 else (1.0 if value <= meta_f else 0.0)

    if ratio is None:
        return (
            "sin_datos",
            "Sin datos",
            None,
            "La meta es cero; no se puede calcular una relación de cumplimiento.",
        )

    warning = float(definition.warning_threshold or 0.97)
    critical = float(definition.critical_threshold or 0.90)
    if ratio >= warning:
        status = "en_plan"
    elif ratio >= critical:
        status = "alerta"
    else:
        status = "critico"

    attainment = round(ratio * 100, 1)
    if mode == AssessmentMode.HIGHER_IS_BETTER:
        reason = (
            f"Valor {format_metric(value, unit)} frente a meta {format_metric(meta_f, unit)} "
            f"({attainment:.1f}% de cumplimiento)."
        )
    else:
        reason = (
            f"Costo/valor {format_metric(value, unit)} frente a meta {format_metric(meta_f, unit)} "
            f"(holgura del {attainment:.1f}%)."
        )
    return status, STATUS_LABELS[status], attainment, reason


def build_kpi_read(
    definition: KpiDefinition,
    observation: KpiObservation | None,
    *,
    domain_name: str | None = None,
    area: Area | None = None,
    installation: Installation | None = None,
) -> KpiRead:
    if area is None and observation is not None:
        area = observation.area
    if installation is None and observation is not None:
        installation = observation.installation
    value = float(observation.value) if observation and observation.value is not None else None
    target = (
        float(observation.target_value)
        if observation and observation.target_value is not None
        else (float(definition.target_value) if definition.target_value is not None else None)
    )
    status, status_label, attainment, reason = _evaluate(definition, value, target)
    return KpiRead(
        code=definition.code,
        name=definition.name,
        description=definition.description,
        domain_code=definition.domain_code,
        domain_name=domain_name or definition.domain_code,
        unit=definition.unit,
        period_label=observation.period_label if observation else None,
        value=value,
        target_value=target if value is not None else None,
        assessment_mode=definition.assessment_mode.value
        if isinstance(definition.assessment_mode, AssessmentMode)
        else str(definition.assessment_mode),
        status=status,
        status_label=status_label,
        status_reason=reason,
        attainment_pct=attainment,
        area_code=area.code if area else None,
        area_name=area.name if area else None,
        installation_code=installation.code if installation else None,
        dataset=dataset_ref(observation.dataset) if observation else None,
        is_executive=definition.is_executive,
        sort_order=definition.sort_order,
    )


def get_latest_observations(
    db: Session,
    *,
    executive_only: bool = False,
    area_id: UUID | None = None,
    installation_ids: list[UUID] | None = None,
    installation_id: UUID | None = None,
) -> dict[str, KpiObservation]:
    """Devuelve la observación más reciente por KPI según los filtros indicados."""
    stmt = (
        select(KpiObservation)
        .join(KpiDefinition, KpiObservation.kpi_id == KpiDefinition.id)
        .join(Dataset, KpiObservation.dataset_id == Dataset.id)
        .where(Dataset.classification != DataClassification.SIMULATED_SCENARIO)
        .options(
            joinedload(KpiObservation.dataset).joinedload(Dataset.source),
            joinedload(KpiObservation.kpi),
            joinedload(KpiObservation.area),
            joinedload(KpiObservation.installation),
        )
        .order_by(KpiObservation.period_end.desc(), KpiObservation.recorded_at.desc())
    )
    if executive_only:
        stmt = stmt.where(KpiDefinition.is_executive.is_(True))
    if area_id is not None:
        area_condition = KpiObservation.area_id == area_id
        if installation_ids:
            area_condition = area_condition | KpiObservation.installation_id.in_(installation_ids)
        stmt = stmt.where(area_condition)
    elif installation_id is not None:
        stmt = stmt.where(KpiObservation.installation_id == installation_id)

    latest: dict[str, KpiObservation] = {}
    for obs in db.scalars(stmt).unique().all():
        latest.setdefault(str(obs.kpi_id), obs)
    return latest


def executive_kpis(db: Session, domain_names: dict[str, str]) -> list[KpiRead]:
    definitions = db.scalars(
        select(KpiDefinition)
        .where(KpiDefinition.is_executive.is_(True))
        .order_by(KpiDefinition.sort_order, KpiDefinition.code)
    ).all()
    latest = get_latest_observations(db, executive_only=True)
    return [
        build_kpi_read(
            definition,
            latest.get(str(definition.id)),
            domain_name=domain_names.get(definition.domain_code),
        )
        for definition in definitions
    ]


def kpis_for_observation_set(
    definitions: Iterable[KpiDefinition],
    observations: dict[str, KpiObservation],
    domain_names: dict[str, str],
) -> list[KpiRead]:
    return [
        build_kpi_read(
            definition,
            observations.get(str(definition.id)),
            domain_name=domain_names.get(definition.domain_code),
        )
        for definition in definitions
    ]


def sort_kpis_by_severity(kpis: Iterable[KpiRead]) -> list[KpiRead]:
    severity: dict[Literal["en_plan", "alerta", "critico", "sin_datos"], int] = {
        "critico": 0,
        "alerta": 1,
        "sin_datos": 2,
        "en_plan": 3,
    }
    return sorted(kpis, key=lambda item: (severity[item.status], item.sort_order, item.code))
