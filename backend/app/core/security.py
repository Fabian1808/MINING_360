import base64
import hashlib
import hmac
import os
import threading
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

from app.core.config import get_settings
from app.core.redis_store import get_redis_client

_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1

_revoked_lock = threading.Lock()
_revoked_jtis: dict[str, float] = {}


def revoke_jti(jti: str | None, expires_at_ts: float | None = None) -> None:
    if not jti:
        return
    now = datetime.now(UTC).timestamp()
    exp = expires_at_ts if expires_at_ts is not None else now + 60 * 60 * 24 * 8
    ttl = max(1, int(exp - now))
    redis_client = get_redis_client()
    if redis_client is not None:
        try:
            redis_client.setex(f"mining360:revoked:{jti}", ttl, "1")
        except Exception:  # noqa: BLE001
            pass
    with _revoked_lock:
        expired = [key for key, ts in _revoked_jtis.items() if ts <= now]
        for key in expired:
            _revoked_jtis.pop(key, None)
        _revoked_jtis[jti] = exp


def is_jti_revoked(jti: str | None) -> bool:
    if not jti:
        return False
    redis_client = get_redis_client()
    if redis_client is not None:
        try:
            if redis_client.exists(f"mining360:revoked:{jti}"):
                return True
        except Exception:  # noqa: BLE001
            pass
    now = datetime.now(UTC).timestamp()
    with _revoked_lock:
        exp = _revoked_jtis.get(jti)
        if exp is None:
            return False
        if exp <= now:
            _revoked_jtis.pop(jti, None)
            return False
        return True


def clear_revoked_tokens() -> None:
    with _revoked_lock:
        _revoked_jtis.clear()


def password_stamp(user: Any) -> str | None:
    """Marca temporal del último cambio de contraseña que viaja como claim `pwc`."""
    changed_at = getattr(user, "password_changed_at", None)
    return changed_at.isoformat() if changed_at is not None else None


def password_stamp_matches(claims: dict[str, Any], user: Any) -> bool:
    """Rechaza tokens emitidos antes del último cambio de contraseña del usuario.

    Si el usuario nunca cambió su contraseña (`password_changed_at` nulo) no se aplica
    la comprobación. Si la cambió, el claim `pwc` del token debe coincidir exactamente.
    """
    expected = password_stamp(user)
    if expected is None:
        return True
    return claims.get("pwc") == expected


def hash_password(password: str) -> str:
    """Hash scrypt con sal aleatoria. Formato: scrypt$N$r$p$salt$hash."""
    salt = os.urandom(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P, dklen=32
    )
    return "scrypt${}${}${}${}${}".format(
        _SCRYPT_N,
        _SCRYPT_R,
        _SCRYPT_P,
        base64.b64encode(salt).decode("ascii"),
        base64.b64encode(digest).decode("ascii"),
    )


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, n, r, p, salt_b64, digest_b64 = stored.split("$")
        if scheme != "scrypt":
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(expected),
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def create_access_token(subject: str, role: str, extra: dict[str, Any] | None = None) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "typ": "access",
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
        "iss": "mining360-api",
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_refresh_token(subject: str, extra: dict[str, Any] | None = None) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": subject,
        "typ": "refresh",
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_refresh_expire_minutes),
        "iss": "mining360-api",
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    payload = jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],
        issuer="mining360-api",
    )
    if payload.get("typ", "access") != "access":
        raise jwt.InvalidTokenError("Tipo de token inválido para acceso.")
    if is_jti_revoked(payload.get("jti")):
        raise jwt.InvalidTokenError("Token revocado.")
    return payload


def decode_refresh_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    payload = jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],
        issuer="mining360-api",
    )
    if payload.get("typ") != "refresh":
        raise jwt.InvalidTokenError("Tipo de token inválido para renovación.")
    if is_jti_revoked(payload.get("jti")):
        raise jwt.InvalidTokenError("Refresh token revocado.")
    return payload
