from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import DbSession, require_permission
from app.models import User
from app.schemas.gerencias import GerenciaListResponse, GerenciaModuleResponse
from app.services.gerencias_service import gerencia_module_payload, gerencias_list_payload

GerenciaReader = Annotated[User, Depends(require_permission("gerencias:read"))]

router = APIRouter(prefix="/gerencias", tags=["Módulos dedicados por gerencia"])


@router.get("", response_model=GerenciaListResponse)
def list_gerencias(db: DbSession, _user: GerenciaReader) -> GerenciaListResponse:
    return GerenciaListResponse(**gerencias_list_payload(db))


@router.get("/{code}", response_model=GerenciaModuleResponse)
def get_gerencia(db: DbSession, _user: GerenciaReader, code: str) -> GerenciaModuleResponse:
    try:
        return GerenciaModuleResponse(**gerencia_module_payload(db, code.upper()))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Módulo de gerencia no encontrado.") from exc
