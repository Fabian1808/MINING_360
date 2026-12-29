from fastapi import APIRouter

from app.api.v1 import (
    areas,
    auth,
    digital_twin,
    etl,
    executive,
    gerencias,
    governance,
    management,
    operations,
    organization,
    processes,
    search,
    scenarios,
    users,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(executive.router)
api_router.include_router(areas.router)
api_router.include_router(organization.router)
api_router.include_router(operations.router)
api_router.include_router(digital_twin.router)
api_router.include_router(processes.router)
api_router.include_router(gerencias.router)
api_router.include_router(governance.router)
api_router.include_router(search.router)
api_router.include_router(etl.router)
api_router.include_router(scenarios.router)
api_router.include_router(management.router)
api_router.include_router(users.router)
