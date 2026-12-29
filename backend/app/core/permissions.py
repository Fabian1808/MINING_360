"""Matriz de permisos por rol de MINING 360 (Fase 2).

Los permisos son capacidades de lectura por módulo. El rol `admin` y los roles
analíticos/ejecutivos ven todos los módulos; `operaciones` se concentra en la
operación física (áreas, gemelo digital, procesos y búsqueda) y no accede al
centro de control ejecutivo ni al catálogo de gobierno de datos.
"""

from __future__ import annotations

from app.models import User, UserRole

EXECUTIVE_READ = "executive:read"
AREAS_READ = "areas:read"
ORGANIZATION_READ = "organization:read"
OPERATIONS_READ = "operations:read"
DIGITAL_TWIN_READ = "digital_twin:read"
PROCESSES_READ = "processes:read"
GOVERNANCE_READ = "governance:read"
SEARCH_READ = "search:read"
GERENCIAS_READ = "gerencias:read"
ETL_MANAGE = "etl:manage"
SCENARIOS_READ = "scenarios:read"
SCENARIOS_WRITE = "scenarios:write"
SCENARIOS_APPROVE = "scenarios:approve"
MANAGEMENT_READ = "management:read"
MANAGEMENT_PROPOSE = "management:propose"
MANAGEMENT_APPROVE = "management:approve"
AUDIT_READ = "audit:read"
USERS_MANAGE = "users:manage"

# Permisos base de lectura expuestos históricamente en /auth/me (compatibilidad con tests).
CORE_READ_PERMISSIONS: tuple[str, ...] = (
    EXECUTIVE_READ,
    AREAS_READ,
    ORGANIZATION_READ,
    OPERATIONS_READ,
    DIGITAL_TWIN_READ,
    PROCESSES_READ,
    GOVERNANCE_READ,
    SEARCH_READ,
)

ALL_PERMISSIONS: tuple[str, ...] = CORE_READ_PERMISSIONS + (
    GERENCIAS_READ,
    ETL_MANAGE,
    SCENARIOS_READ,
    SCENARIOS_WRITE,
    SCENARIOS_APPROVE,
    MANAGEMENT_READ,
    MANAGEMENT_PROPOSE,
    MANAGEMENT_APPROVE,
    AUDIT_READ,
    USERS_MANAGE,
)

ROLE_PERMISSIONS: dict[UserRole, tuple[str, ...]] = {
    UserRole.ADMIN: ALL_PERMISSIONS,
    UserRole.EJECUTIVO: CORE_READ_PERMISSIONS
    + (
        GERENCIAS_READ,
        SCENARIOS_READ,
        SCENARIOS_WRITE,
        SCENARIOS_APPROVE,
        MANAGEMENT_READ,
        MANAGEMENT_PROPOSE,
        MANAGEMENT_APPROVE,
        AUDIT_READ,
    ),
    UserRole.ANALISTA: CORE_READ_PERMISSIONS
    + (
        GERENCIAS_READ,
        ETL_MANAGE,
        SCENARIOS_READ,
        SCENARIOS_WRITE,
        MANAGEMENT_READ,
        MANAGEMENT_PROPOSE,
        AUDIT_READ,
    ),
    UserRole.OPERACIONES: (
        AREAS_READ,
        ORGANIZATION_READ,
        OPERATIONS_READ,
        DIGITAL_TWIN_READ,
        PROCESSES_READ,
        SEARCH_READ,
        SCENARIOS_READ,
        MANAGEMENT_READ,
        MANAGEMENT_PROPOSE,
    ),
}


def permissions_for_role(role: UserRole) -> list[str]:
    """Devuelve los permisos del rol en orden estable para la API y la UI."""
    return list(ROLE_PERMISSIONS.get(role, ()))


def has_permission(user: User, permission: str) -> bool:
    return permission in ROLE_PERMISSIONS.get(user.role, ())
