from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import DbSession, require_permission
from app.models import User
from app.schemas.operations import OperationsOverview, SeriesResponse
from app.services.operations_service import overview_payload, series_payload

OperationsReader = Annotated[User, Depends(require_permission("operations:read"))]

router = APIRouter(prefix="/operations", tags=["Datos operativos 12 meses"])


@router.get("/overview", response_model=OperationsOverview)
def overview(db: DbSession, _user: OperationsReader) -> OperationsOverview:
    return OperationsOverview(**overview_payload(db))


@router.get("/series", response_model=SeriesResponse)
def series(
    db: DbSession,
    _user: OperationsReader,
    kpi_codes: str | None = Query(default=None, description="Códigos KPI separados por coma"),
    months: int = Query(default=12, ge=1, le=24),
) -> SeriesResponse:
    codes = [c.strip() for c in kpi_codes.split(",") if c.strip()] if kpi_codes else None
    return SeriesResponse(**series_payload(db, kpi_codes=codes, months=months))
