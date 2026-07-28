from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class SpaceCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    is_shared: bool = False


class SpaceResponse(BaseModel):
    id: UUID
    name: str
    owner_id: UUID
    is_shared: bool = False
    status: str
    role: str
    created_at: datetime


class MemberResponse(BaseModel):
    user_id: UUID
    username: str
    role: str
    status: str
    assigned_at: datetime


class MemberUpsertRequest(BaseModel):
    user_id: UUID
    role: str
