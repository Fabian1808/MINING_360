from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from app.api.deps import DbSession, require_permission
from app.models import DataClassification, DataSource, Dataset, DatasetRecord, KpiObservation, User
from app.schemas.governance import (
    DatasetRead,
    GovernanceOverview,
    GovernanceSummary,
    SourceRead,
)
from app.services.kpi_service import CLASSIFICATION_LABELS, dataset_ref

GovernanceReader = Annotated[User, Depends(require_permission("governance:read"))]

router = APIRouter(prefix="/governance", tags=["Gobierno de datos"])

POLICY_NOTES = [
    "Los conectores ETL validadores (`minem_boletin_v1`, `oefa_monitoreo_v1`) están disponibles en /api/v1/etl y /management; las fuentes oficiales permanecen en estado 'registered' hasta recibir una ingesta explícita.",
    "Los datos sintéticos de demostración se identifican con la etiqueta «Dato sintético de demostración» y no representan a ninguna empresa ni operación real.",
    "Una estadística pública sectorial nunca se trata como presupuesto interno de una empresa.",
    "Los escenarios simulados se almacenan con clasificación propia (`simulated_scenario`) y nunca se mezclan con observaciones históricas ni ejecutivas.",
    "Cada observación de KPI referencia un dataset con institución, periodo, unidad, transformaciones y nota de calidad.",
]


@router.get("/overview", response_model=GovernanceOverview)
def overview(db: DbSession, _user: GovernanceReader) -> GovernanceOverview:
    sources = db.scalars(select(DataSource).order_by(DataSource.is_official.desc(), DataSource.code)).all()
    datasets = (
        db.scalars(select(Dataset).options(joinedload(Dataset.source)).order_by(Dataset.code))
        .unique()
        .all()
    )
    obs_counts = dict(
        db.execute(
            select(KpiObservation.dataset_id, func.count(KpiObservation.id)).group_by(
                KpiObservation.dataset_id
            )
        ).all()
    )
    record_counts = dict(
        db.execute(
            select(DatasetRecord.dataset_id, func.count(DatasetRecord.id)).group_by(
                DatasetRecord.dataset_id
            )
        ).all()
    )
    ds_count_by_source: dict = {}
    for ds in datasets:
        ds_count_by_source[ds.source_id] = ds_count_by_source.get(ds.source_id, 0) + 1

    source_reads = [
        SourceRead(
            code=s.code,
            name=s.name,
            institution=s.institution,
            url=s.url,
            license=s.license,
            access_notes=s.access_notes,
            is_official=s.is_official,
            connector_status=s.connector_status,
            last_verified_at=s.last_verified_at.isoformat() if s.last_verified_at else None,
            dataset_count=ds_count_by_source.get(s.id, 0),
        )
        for s in sources
    ]

    dataset_reads: list[DatasetRead] = []
    counts = {cls.value: 0 for cls in DataClassification}
    for ds in datasets:
        ref = dataset_ref(ds)
        if ref is None:
            continue
        cls_value = ds.classification.value if hasattr(ds.classification, "value") else str(ds.classification)
        counts[cls_value] = counts.get(cls_value, 0) + 1
        dataset_reads.append(
            DatasetRead(
                **ref.model_dump(),
                description=ds.description,
                publication_date=ds.publication_date.isoformat() if ds.publication_date else None,
                download_date=ds.download_date.isoformat() if ds.download_date else None,
                transformations=ds.transformations,
                observation_count=obs_counts.get(ds.id, 0) + record_counts.get(ds.id, 0),
            )
        )

    return GovernanceOverview(
        summary=GovernanceSummary(
            source_count=len(sources),
            dataset_count=len(datasets),
            public_real_datasets=counts.get(DataClassification.PUBLIC_REAL.value, 0),
            authorized_business_datasets=counts.get(DataClassification.AUTHORIZED_BUSINESS.value, 0),
            synthetic_demo_datasets=counts.get(DataClassification.SYNTHETIC_DEMO.value, 0),
            simulated_scenario_datasets=counts.get(DataClassification.SIMULATED_SCENARIO.value, 0),
        ),
        sources=source_reads,
        datasets=dataset_reads,
        policy_notes=POLICY_NOTES,
    )
