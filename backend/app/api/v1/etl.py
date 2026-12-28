from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.deps import DbSession, require_permission
from app.etl import CONNECTOR_REGISTRY
from app.models import AuditEvent, DataClassification, DataSource, Dataset, DatasetRecord, User

GovernanceReader = Annotated[User, Depends(require_permission("governance:read"))]
EtlManager = Annotated[User, Depends(require_permission("etl:manage"))]

router = APIRouter(prefix="/etl", tags=["Conectores ETL"])


class EtlValidateRequest(BaseModel):
    connector_code: str = Field(default="minem_boletin_v1", min_length=2, max_length=60)
    format: Literal["csv", "json"] = "csv"
    payload: str = Field(min_length=1, max_length=500_000)


class EtlIngestRequest(EtlValidateRequest):
    dataset_code: str = Field(min_length=3, max_length=60, pattern=r"^[A-Z0-9][A-Z0-9_-]*$")
    dataset_name: str = Field(min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    institution: str = Field(default="Ministerio de Energía y Minas (MINEM)", min_length=2, max_length=180)
    source_url: str | None = Field(default=None, max_length=500)
    license: str = Field(default="Datos abiertos del Estado peruano (verificar términos de la fuente)", max_length=200)
    classification: Literal["public_real", "authorized_business", "synthetic_demo"] = "public_real"


@router.get("/connectors")
def list_connectors(db: DbSession, _user: GovernanceReader) -> dict:
    sources = {
        s.code: s
        for s in db.scalars(select(DataSource)).all()
    }
    items = []
    for connector in CONNECTOR_REGISTRY.values():
        source = sources.get(connector.source_code)
        meta = connector.describe()
        meta["connector_status"] = source.connector_status if source else "unregistered"
        meta["last_verified_at"] = source.last_verified_at.isoformat() if (source and source.last_verified_at) else None
        items.append(meta)
    return {"connectors": items}


@router.post("/validate")
def validate_payload(body: EtlValidateRequest, _user: EtlManager) -> dict:
    connector = CONNECTOR_REGISTRY.get(body.connector_code)
    if connector is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Conector '{body.connector_code}' no registrado.",
        )
    report = connector.validate(body.payload, body.format)
    return report.to_dict(include_rows=True)


@router.post("/ingest", status_code=status.HTTP_201_CREATED)
def ingest_payload(body: EtlIngestRequest, db: DbSession, user: EtlManager) -> dict:
    connector = CONNECTOR_REGISTRY.get(body.connector_code)
    if connector is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Conector '{body.connector_code}' no registrado.",
        )

    if body.classification == "public_real" and not (body.source_url or "").startswith(("https://", "http://")):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Un dataset 'public_real' requiere 'source_url' verificable (https:// o http://).",
        )

    report = connector.validate(body.payload, body.format)
    if not report.valid:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "message": "El payload no superó las validaciones de calidad ETL.",
                "report": report.to_dict(include_rows=False),
            },
        )

    source = db.scalar(select(DataSource).where(DataSource.code == connector.source_code))
    if source is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"La fuente '{connector.source_code}' no existe en el catálogo.",
        )

    existing = db.scalar(select(Dataset).where(Dataset.code == body.dataset_code))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe un dataset con el código '{body.dataset_code}'.",
        )

    now = datetime.now(UTC)
    period_covered = (
        f"{report.periods[0]} a {report.periods[-1]}"
        if len(report.periods) > 1
        else (report.periods[0] if report.periods else None)
    )
    quality_note = (
        f"Ingesta ETL validada ({report.valid_row_count}/{report.row_count} filas válidas, "
        f"{report.warning_count} advertencias, 0 errores). "
        f"Clasificación: {body.classification}. SHA-256={report.checksum_sha256[:16]}."
    )
    dataset = Dataset(
        code=body.dataset_code,
        source_id=source.id,
        name=body.dataset_name,
        description=body.description
        or f"Serie ingerida mediante conector {connector.code} ({', '.join(report.commodities)}).",
        classification=DataClassification(body.classification),
        institution=body.institution,
        source_url=body.source_url,
        download_date=now,
        period_covered=period_covered,
        unit="TMF",
        transformations=report.transformations,
        quality_note=quality_note,
        license=body.license,
    )
    source.connector_status = "active"
    source.last_verified_at = now
    db.add(dataset)
    db.flush()

    # Persistir las filas normalizadas validadas para que el dataset tenga datos consultables
    # y trazables (antes solo se creaba la ficha del catálogo y las filas se descartaban).
    records = [
        DatasetRecord(
            dataset_id=dataset.id,
            row_index=index,
            period=str(row["periodo"]) if row.get("periodo") not in (None, "") else None,
            payload=row,
        )
        for index, row in enumerate(report.normalized_rows)
    ]
    db.add_all(records)

    db.add(
        AuditEvent(
            actor_id=user.id,
            actor_email=user.email,
            action="etl.ingest",
            entity_type="dataset",
            entity_id=body.dataset_code,
            details={
                "connector_code": connector.code,
                "classification": body.classification,
                "row_count": report.row_count,
                "valid_row_count": report.valid_row_count,
                "records_persisted": len(records),
                "warning_count": report.warning_count,
                "checksum_sha256": report.checksum_sha256,
            },
        )
    )
    db.commit()

    return {
        "dataset_code": dataset.code,
        "classification": dataset.classification.value,
        "period_covered": dataset.period_covered,
        "source_code": source.code,
        "connector_status": source.connector_status,
        "records_persisted": len(records),
        "report": report.to_dict(include_rows=False),
    }
