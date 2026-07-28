from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class MemberResponse(BaseModel):
    user_id: str
    username: str
    role: str
    status: str
    assigned_at: datetime


class MemberCreateRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    role: str = Field(min_length=1, max_length=32)


class MemberRoleUpdateRequest(BaseModel):
    role: str = Field(min_length=1, max_length=32)
