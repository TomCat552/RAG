from __future__ import annotations

from fastapi import APIRouter, Response

from app.api.deps import CurrentUser
from app.schemas.config import ConfigItem, ConfigUpdateRequest
from app.services.config_service import delete_config, list_configs, update_config


router = APIRouter()


@router.get("", response_model=list[ConfigItem])
def list_configs_endpoint(user: CurrentUser) -> list[dict]:
    return list_configs(user["id"])


@router.put("/{config_key}", response_model=ConfigItem)
def update_config_endpoint(
    config_key: str,
    payload: ConfigUpdateRequest,
    user: CurrentUser,
) -> dict:
    return update_config(user["id"], config_key, payload.config_value, payload.description)


@router.delete("/{config_key}")
def delete_config_endpoint(config_key: str, user: CurrentUser) -> Response:
    delete_config(user["id"], config_key)
    return Response(status_code=204)
