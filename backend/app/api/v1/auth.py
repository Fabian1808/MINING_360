from datetime import UTC, datetime
from uuid import UUID

import jwt
from fastapi import APIRouter, HTTPException, Request, Response, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession, bearer_scheme
from app.core.config import get_settings
from app.core.permissions import permissions_for_role
from app.core.rate_limit import rate_limiter
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_access_token,
    decode_refresh_token,
    password_stamp,
    password_stamp_matches,
    revoke_jti,
    verify_password,
)
from app.models import AuditEvent, User, UserRole
from app.schemas.auth import LoginRequest, RefreshRequest, TokenResponse, UserRead
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials

router = APIRouter(prefix="/auth", tags=["Autenticación"])

REFRESH_COOKIE_NAME = "mining360_refresh"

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
        permissions=permissions_for_role(user.role),
    )


def _token_extra(user: User) -> dict[str, str]:
    """Claims adicionales: email y marca de cambio de contraseña (si existe)."""
    extra = {"email": user.email}
    stamp = password_stamp(user)
    if stamp is not None:
        extra["pwc"] = stamp
    return extra


def _issue_tokens(user: User) -> tuple[str, str]:
    extra = _token_extra(user)
    access = create_access_token(str(user.id), user.role.value, extra)
    refresh = create_refresh_token(str(user.id), {"pwc": extra["pwc"]} if "pwc" in extra else None)
    return access, refresh


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=settings.jwt_refresh_expire_minutes * 60,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/api/v1/auth",
    )


def _enforce_auth_rate_limit(request: Request, bucket: str) -> None:
    settings = get_settings()
    if settings.environment.lower() == "test":
        return
    client_ip = request.client.host if request.client else "unknown"
    allowed, retry_after = rate_limiter.allow(
        f"auth:{bucket}:{client_ip}",
        limit=settings.rate_limit_auth_per_minute,
        window_seconds=60.0,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Demasiados intentos de autenticación. Intenta nuevamente en breve.",
            headers={"Retry-After": str(retry_after)},
        )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, response: Response, db: DbSession) -> TokenResponse:
    _enforce_auth_rate_limit(request, "login")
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
    token, refresh = _issue_tokens(user)
    _set_refresh_cookie(response, refresh)
    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.jwt_expire_minutes,
        user=to_user_read(user),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_session(
    request: Request,
    response: Response,
    db: DbSession,
    payload: RefreshRequest | None = None,
) -> TokenResponse:
    _enforce_auth_rate_limit(request, "refresh")
    raw_token = (payload.refresh_token if payload and payload.refresh_token else None) or request.cookies.get(REFRESH_COOKIE_NAME)
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Sesión de renovación inválida o expirada.",
    )
    if not raw_token:
        raise unauthorized
    try:
        claims = decode_refresh_token(raw_token)
        user_id = UUID(claims["sub"])
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise unauthorized from exc

    user = db.get(User, user_id)
    if user is None or not user.is_active or not password_stamp_matches(claims, user):
        raise unauthorized

    revoke_jti(claims.get("jti"), float(claims["exp"]) if "exp" in claims else None)
    settings = get_settings()
    new_access, new_refresh = _issue_tokens(user)
    _set_refresh_cookie(response, new_refresh)
    return TokenResponse(
        access_token=new_access,
        expires_in_minutes=settings.jwt_expire_minutes,
        user=to_user_read(user),
    )


@router.post("/logout", status_code=status.HTTP_200_OK)
def logout(
    request: Request,
    response: Response,
    db: DbSession,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict[str, str]:
    actor_id = None
    actor_email = None
    if credentials is not None:
        try:
            claims = decode_access_token(credentials.credentials)
            revoke_jti(claims.get("jti"), float(claims["exp"]) if "exp" in claims else None)
            actor_id = UUID(claims["sub"])
            actor_email = claims.get("email")
        except (jwt.PyJWTError, KeyError, ValueError):
            pass

    refresh_cookie = request.cookies.get(REFRESH_COOKIE_NAME)
    if refresh_cookie:
        try:
            rclaims = decode_refresh_token(refresh_cookie)
            revoke_jti(rclaims.get("jti"), float(rclaims["exp"]) if "exp" in rclaims else None)
        except jwt.PyJWTError:
            pass

    response.delete_cookie(key=REFRESH_COOKIE_NAME, path="/api/v1/auth")
    if actor_id is not None:
        db.add(
            AuditEvent(
                actor_id=actor_id,
                actor_email=actor_email,
                action="auth.logout",
                entity_type="user",
                entity_id=str(actor_id),
                details={},
            )
        )
        db.commit()
    return {"status": "signed_out"}


@router.get("/me", response_model=UserRead)
def me(user: CurrentUser) -> UserRead:
    return to_user_read(user)
