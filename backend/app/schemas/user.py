from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class UserResponse(BaseModel):
    id: str
    username: str
    role: str
    status: str
    created_at: str


class UserCreateRequest(BaseModel):
    username: str = Field(min_length=3, max_length=100)
    password: str = Field(min_length=8, max_length=128)
    role: str = Field(default="USER", max_length=32)


class UserUpdateRequest(BaseModel):
    role: str | None = Field(default=None, max_length=32)
    status: str | None = Field(default=None, max_length=32)


class UserPasswordUpdateRequest(BaseModel):
    new_password: str = Field(min_length=8, max_length=128)


class UserListResponse(BaseModel):
    users: list[UserResponse]
    total: int
