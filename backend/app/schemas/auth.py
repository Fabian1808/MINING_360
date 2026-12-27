from typing import Literal

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=160)
    password: str = Field(min_length=6, max_length=128)


class UserRead(BaseModel):
    id: str
    email: str
    full_name: str
    role: Literal["admin", "ejecutivo", "operaciones", "analista"]
    role_label: str
    permissions: list[str]


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user: UserRead


class RefreshRequest(BaseModel):
    refresh_token: str | None = None
