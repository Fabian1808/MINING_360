from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.core.config import get_settings
from app.core.security import create_access_token, verify_password
from app.models import AuditEvent, User, UserRole
from app.schemas.auth import LoginRequest, TokenResponse, UserRead

router = APIRouter(prefix="/auth", tags=["Autenticación"])

ROLE_LABELS: dict[UserRole, str] = {
    UserRole.ADMIN: "Administrador",
    UserRole.EJECUTIVO: "Dirección Ejecutiva",
    UserRole.OPERACIONES: "Operaciones",
    UserRole.ANALISTA: "Analista",
}


def to_user_read(user: User) -> UserRead:
    return UserRead(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        role=user.role.value,  # type: ignore[arg-type]
        role_label=ROLE_LABELS.get(user.role, user.role.value),
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: DbSession) -> TokenResponse:
    email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas.",
        )
    settings = get_settings()
    user.last_login_at = datetime.now(UTC)
    db.add(
        AuditEvent(
            actor_id=user.id,
            actor_email=user.email,
            action="auth.login",
            entity_type="user",
            entity_id=str(user.id),
            details={"role": user.role.value},
        )
    )
    db.commit()
    token = create_access_token(str(user.id), user.role.value, {"email": user.email})
    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.jwt_expire_minutes,
        user=to_user_read(user),
    )


@router.get("/me", response_model=UserRead)
def me(user: CurrentUser) -> UserRead:
    return to_user_read(user)
