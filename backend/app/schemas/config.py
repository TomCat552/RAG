from __future__ import annotations

from pydantic import BaseModel, Field


class ConfigItem(BaseModel):
    id: str
    config_key: str
    config_value: str | None = None
    description: str | None = None
    updated_at: str | None = None


class ConfigUpdateRequest(BaseModel):
    config_value: str
    description: str | None = None
