from fastapi import APIRouter

from app.api.v1 import areas, auth, digital_twin, executive, governance, processes, search

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(executive.router)
api_router.include_router(areas.router)
api_router.include_router(digital_twin.router)
api_router.include_router(processes.router)
api_router.include_router(governance.router)
api_router.include_router(search.router)
