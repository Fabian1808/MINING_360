"""Gestión de usuarios y contraseñas (P0-4).

- `GET/POST /users` y `PATCH /users/{id}` y `POST /users/{id}/password`: solo `admin`
  (permiso `users:manage`). Se desactiva en lugar de borrar para conservar la auditoría.
- `POST /users/me/password`: cualquier usuario autenticado cambia su propia contraseña.

Las contraseñas nunca se registran en auditoría. Todo cambio de contraseña actualiza
`password_changed_at`, lo que invalida los access/refresh tokens emitidos antes.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select

from app.api.deps import CurrentUser, DbSession, require_permission
from app.api.v1.auth import ROLE_LABELS, _enforce_auth_rate_limit
from app.core.security import hash_password, verify_password
from app.models import AuditEvent, User, UserRole

UsersManager = Annotated[User, Depends(require_permission("users:manage"))]

router = APIRouter(prefix="/users", tags=["Usuarios"])

RoleName = Literal["admin", "ejecutivo", "operaciones", "analista"]
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PASSWORD_MIN_LENGTH = 12


def _clean_full_name(value: str) -> str:
    cleaned = " ".join(value.split())
    if len(cleaned) < 2:
        raise ValueError("El nombre completo debe tener al menos 2 caracteres.")
    return cleaned


def _validate_password(value: str) -> str:
    if len(value) < PASSWORD_MIN_LENGTH:
        raise ValueError(f"La contraseña debe tener al menos {PASSWORD_MIN_LENGTH} caracteres.")
    if len(value) > 128:
        raise ValueError("La contraseña no puede superar 128 caracteres.")
    if not value.strip():
        raise ValueError("La contraseña no puede estar vacía.")
    return value


class UserAdminRead(BaseModel):
    id: str
    email: str
    full_name: str
    role: RoleName
    role_label: str
    is_active: bool
    last_login_at: str | None
    created_at: str | None
    password_changed_at: str | None


class RoleOption(BaseModel):
    value: RoleName
    label: str


class UsersListResponse(BaseModel):
    items: list[UserAdminRead]
    roles: list[RoleOption]


class UserCreate(BaseModel):
    email: str = Field(min_length=5, max_length=160)
    full_name: str = Field(min_length=2, max_length=160)
    role: RoleName
    password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        email = value.strip().lower()
        if not _EMAIL_RE.match(email):
            raise ValueError("Correo electrónico inválido.")
        return email

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, value: str) -> str:
        return _clean_full_name(value)

    @field_validator("password")
    @classmethod
    def strong_enough(cls, value: str) -> str:
        return _validate_password(value)


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=160)
    role: RoleName | None = None
    is_active: bool | None = None

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, value: str | None) -> str | None:
        return None if value is None else _clean_full_name(value)


class PasswordReset(BaseModel):
    new_password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=128)

    @field_validator("new_password")
    @classmethod
    def strong_enough(cls, value: str) -> str:
        return _validate_password(value)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=128)

    @field_validator("new_password")
    @classmethod
    def strong_enough(cls, value: str) -> str:
        return _validate_password(value)


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def _serialize(user: User) -> UserAdminRead:
    return UserAdminRead(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        role=user.role.value,  # type: ignore[arg-type]
        role_label=ROLE_LABELS.get(user.role, user.role.value),
        is_active=user.is_active,
        last_login_at=_iso(user.last_login_at),
        created_at=_iso(user.created_at),
        password_changed_at=_iso(user.password_changed_at),
    )


@router.get("", response_model=UsersListResponse)
def list_users(db: DbSession, _manager: UsersManager) -> UsersListResponse:
    rows = db.scalars(select(User).order_by(User.created_at.asc(), User.email.asc())).all()
    return UsersListResponse(
        items=[_serialize(row) for row in rows],
        roles=[RoleOption(value=role.value, label=ROLE_LABELS[role]) for role in UserRole],  # type: ignore[arg-type]
    )


@router.post("", response_model=UserAdminRead, status_code=status.HTTP_201_CREATED)
def create_user(body: UserCreate, db: DbSession, manager: UsersManager) -> UserAdminRead:
    existing = db.scalar(select(User).where(User.email == body.email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe un usuario con ese correo electrónico.",
        )
    role = UserRole(body.role)
    user = User(
        email=body.email,
        full_name=body.full_name,
        role=role,
        password_hash=hash_password(body.password),
        is_active=True,
    )
    db.add(user)
    db.flush()
    db.add(
        AuditEvent(
            actor_id=manager.id,
            actor_email=manager.email,
            action="user.create",
            entity_type="user",
            entity_id=str(user.id),
            details={"email": user.email, "role": role.value},
        )
    )
    db.commit()
    db.refresh(user)
    return _serialize(user)


@router.post("/me/password")
def change_own_password(
    body: PasswordChange,
    request: Request,
    db: DbSession,
    user: CurrentUser,
) -> dict[str, str]:
    _enforce_auth_rate_limit(request, "password")
    if not verify_password(body.current_password, user.password_hash):
        # 400 (no 401) para no disparar el cierre de sesión automático del frontend.
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La contraseña actual no es correcta.",
        )
    if verify_password(body.new_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="La nueva contraseña debe ser distinta de la actual.",
        )
    user.password_hash = hash_password(body.new_password)
    user.password_changed_at = datetime.now(UTC)
    db.add(
        AuditEvent(
            actor_id=user.id,
            actor_email=user.email,
            action="user.password_changed",
            entity_type="user",
            entity_id=str(user.id),
            details={},
        )
    )
    db.commit()
    return {"status": "password_updated"}


@router.patch("/{user_id}", response_model=UserAdminRead)
def update_user(
    user_id: UUID,
    body: UserUpdate,
    db: DbSession,
    manager: UsersManager,
) -> UserAdminRead:
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado.")
    if not body.model_fields_set:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Debe indicar al menos un campo a modificar.",
        )

    changes: dict[str, Any] = {}
    new_full_name = target.full_name
    if body.full_name is not None and body.full_name != target.full_name:
        new_full_name = body.full_name
        changes["full_name"] = {"from": target.full_name, "to": new_full_name}

    new_role = target.role
    if body.role is not None:
        candidate_role = UserRole(body.role)
        if candidate_role != target.role:
            new_role = candidate_role
            changes["role"] = {"from": target.role.value, "to": candidate_role.value}

    new_active = target.is_active
    if body.is_active is not None and body.is_active != target.is_active:
        new_active = body.is_active
        changes["is_active"] = {"from": target.is_active, "to": new_active}

    # Evita que un administrador se bloquee a sí mismo o que desaparezca el último admin activo.
    if target.id == manager.id:
        if new_role != target.role:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="No puedes cambiar tu propio rol.",
            )
        if not new_active:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="No puedes desactivar tu propia cuenta.",
            )
    removes_active_admin = (
        target.role == UserRole.ADMIN
        and target.is_active
        and (new_role != UserRole.ADMIN or not new_active)
    )
    if removes_active_admin:
        other_admins = db.scalar(
            select(func.count())
            .select_from(User)
            .where(
                User.role == UserRole.ADMIN,
                User.is_active.is_(True),
                User.id != target.id,
            )
        )
        if not other_admins:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Debe existir al menos un administrador activo.",
            )

    if changes:
        target.full_name = new_full_name
        target.role = new_role
        target.is_active = new_active
        db.add(
            AuditEvent(
                actor_id=manager.id,
                actor_email=manager.email,
                action="user.update",
                entity_type="user",
                entity_id=str(target.id),
                details={"email": target.email, "changes": changes},
            )
        )
        db.commit()
        db.refresh(target)
    return _serialize(target)


@router.post("/{user_id}/password")
def reset_user_password(
    user_id: UUID,
    body: PasswordReset,
    db: DbSession,
    manager: UsersManager,
) -> dict[str, str]:
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado.")
    if verify_password(body.new_password, target.password_hash):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="La nueva contraseña debe ser distinta de la actual.",
        )
    target.password_hash = hash_password(body.new_password)
    target.password_changed_at = datetime.now(UTC)
    db.add(
        AuditEvent(
            actor_id=manager.id,
            actor_email=manager.email,
            action="user.password_reset",
            entity_type="user",
            entity_id=str(target.id),
            details={"email": target.email},
        )
    )
    db.commit()
    return {"status": "password_updated", "user_id": str(target.id)}
