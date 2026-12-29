from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.deps import DbSession, require_permission
from app.etl import (
    ADAPTERS_NOTE,
    CONNECTOR_REGISTRY,
    INTEGRATION_ADAPTERS,
    EtlConnector,
    EtlRunReport,
    xlsx_payload_to_csv,
)
from app.etl.base import sha256_text
from app.models import (
    AuditEvent,
    DataClassification,
    DataSource,
    Dataset,
    DatasetRecord,
    ImportJob,
    User,
)

GovernanceReader = Annotated[User, Depends(require_permission("governance:read"))]
EtlManager = Annotated[User, Depends(require_permission("etl:manage"))]

router = APIRouter(prefix="/etl", tags=["Conectores ETL"])

EtlFormat = Literal["csv", "json", "xlsx"]


class EtlValidateRequest(BaseModel):
    connector_code: str = Field(default="minem_boletin_v1", min_length=2, max_length=60)
    format: EtlFormat = "csv"
    payload: str = Field(min_length=1, max_length=500_000)


class EtlIngestRequest(EtlValidateRequest):
    dataset_code: str = Field(min_length=3, max_length=60, pattern=r"^[A-Z0-9][A-Z0-9_-]*$")
    dataset_name: str = Field(min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    institution: str = Field(default="Ministerio de Energía y Minas (MINEM)", min_length=2, max_length=180)
    source_url: str | None = Field(default=None, max_length=500)
    license: str = Field(default="Datos abiertos del Estado peruano (verificar términos de la fuente)", max_length=200)
    classification: Literal["public_real", "authorized_business", "synthetic_demo"] = "public_real"
    file_name: str | None = Field(default=None, max_length=240)


def _run_validation(connector: EtlConnector, payload: str, fmt: EtlFormat) -> EtlRunReport:
    if fmt != "xlsx":
        return connector.validate(payload, fmt)
    try:
        csv_text = xlsx_payload_to_csv(payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    report = connector.validate(csv_text, "csv")
    report.format = "xlsx"
    report.checksum_sha256 = sha256_text(payload)
    report.transformations = (
        "Conversión XLSX→CSV de la primera hoja sin imputación de valores; "
        + report.transformations
    )
    return report


def _serialize_import_job(job: ImportJob) -> dict:
    return {
        "code": job.code,
        "source_system": job.source_system,
        "dataset_code": job.dataset_code,
        "file_name": job.file_name,
        "status": job.status,
        "rows_total": job.rows_total,
        "rows_loaded": job.rows_loaded,
        "rows_duplicated": job.rows_duplicated,
        "rows_rejected": job.rows_rejected,
        "started_at": job.started_at.isoformat() if job.started_at else None,
        "finished_at": job.finished_at.isoformat() if job.finished_at else None,
        "created_by": job.created_by,
        "error_summary": job.error_summary,
        "quality_note": job.quality_note,
    }


def _next_import_job_code(db: DbSession) -> str:
    prefix = f"IMP-{datetime.now(UTC).year}-"
    codes = db.scalars(select(ImportJob.code).where(ImportJob.code.like(f"{prefix}%"))).all()
    max_seq = 0
    for code in codes:
        suffix = code[len(prefix):]
        if suffix.isdigit():
            max_seq = max(max_seq, int(suffix))
    return f"{prefix}{max_seq + 1:03d}"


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


@router.get("/adapters")
def list_adapters(_user: GovernanceReader) -> dict:
    return {
        "adapters": [dict(item) for item in INTEGRATION_ADAPTERS],
        "note": ADAPTERS_NOTE,
    }


@router.get("/overview")
def data_center_overview(db: DbSession, _user: GovernanceReader) -> dict:
    jobs = db.scalars(
        select(ImportJob).order_by(ImportJob.started_at.desc(), ImportJob.code.desc())
    ).all()
    items = [_serialize_import_job(job) for job in jobs]
    rows_total = sum(job.rows_total for job in jobs)
    rows_loaded = sum(job.rows_loaded for job in jobs)
    rows_duplicated = sum(job.rows_duplicated for job in jobs)
    rows_rejected = sum(job.rows_rejected for job in jobs)
    completed = sum(1 for job in jobs if job.status == "completado")
    return {
        "summary": {
            "imports_total": len(jobs),
            "rows_total": rows_total,
            "rows_loaded": rows_loaded,
            "rows_duplicated": rows_duplicated,
            "rows_rejected": rows_rejected,
            "load_rate_pct": round(rows_loaded / rows_total * 100, 1) if rows_total else None,
            "completed_imports": completed,
            "imports_with_issues": len(jobs) - completed,
            "last_import_at": items[0]["started_at"] if items else None,
        },
        "import_jobs": items,
    }


@router.get("/import-jobs")
def list_import_jobs(
    db: DbSession,
    _user: GovernanceReader,
    limit: int = Query(default=100, ge=1, le=200),
) -> dict:
    jobs = db.scalars(
        select(ImportJob)
        .order_by(ImportJob.started_at.desc(), ImportJob.code.desc())
        .limit(limit)
    ).all()
    return {"items": [_serialize_import_job(job) for job in jobs]}


@router.post("/validate")
def validate_payload(body: EtlValidateRequest, _user: EtlManager) -> dict:
    connector = CONNECTOR_REGISTRY.get(body.connector_code)
    if connector is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Conector '{body.connector_code}' no registrado.",
        )
    report = _run_validation(connector, body.payload, body.format)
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

    report = _run_validation(connector, body.payload, body.format)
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
    started_at = now
    file_name = (body.file_name or f"{body.dataset_code.lower()}.{body.format}").strip()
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

    rejected_rows, duplicate_rows = report.issue_row_counts()
    job_code = _next_import_job_code(db)
    job = ImportJob(
        code=job_code,
        source_system=f"ETL {connector.source_code} · {body.format.upper()}",
        dataset_code=dataset.code,
        file_name=file_name,
        status="completado_con_errores" if (rejected_rows or duplicate_rows) else "completado",
        rows_total=report.row_count,
        rows_loaded=report.valid_row_count,
        rows_duplicated=duplicate_rows,
        rows_rejected=rejected_rows,
        started_at=started_at,
        finished_at=now,
        created_by=user.email,
        error_summary=(
            f"{rejected_rows} filas rechazadas; {duplicate_rows} duplicados omitidos."
            if (rejected_rows or duplicate_rows)
            else None
        ),
        quality_note=quality_note,
        dataset_id=dataset.id,
    )
    db.add(job)

    db.add(
        AuditEvent(
            actor_id=user.id,
            actor_email=user.email,
            action="etl.ingest",
            entity_type="dataset",
            entity_id=body.dataset_code,
            details={
                "connector_code": connector.code,
                "format": body.format,
                "file_name": file_name,
                "import_job_code": job_code,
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
        "import_job_code": job.code,
        "file_name": job.file_name,
        "format": body.format,
        "report": report.to_dict(include_rows=False),
    }
