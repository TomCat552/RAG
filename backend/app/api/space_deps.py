from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, Path

from app.api.deps import CurrentUser
from app.services.space_service import get_space_access


def require_space_access(
    space_id: Annotated[UUID, Path()],
    user: CurrentUser,
) -> dict:
    return get_space_access(user["id"], space_id)


SpaceAccess = Annotated[dict, Depends(require_space_access)]


def require_space_admin(access: SpaceAccess) -> dict:
    if access["role"] != "ADMIN":
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return access


def require_space_member_or_admin(access: SpaceAccess) -> dict:
    """要求成员或管理员权限（排除只读）"""
    if access["role"] not in ("ADMIN", "MEMBER"):
        raise HTTPException(status_code=403, detail="需要成员或管理员权限")
    return access


def require_not_readonly(access: SpaceAccess) -> dict:
    """要求非只读权限"""
    if access["role"] == "READONLY":
        raise HTTPException(status_code=403, detail="只读用户无法执行此操作")
    return access


SpaceAdminAccess = Annotated[dict, Depends(require_space_admin)]
SpaceMemberAccess = Annotated[dict, Depends(require_space_member_or_admin)]
SpaceWriteAccess = Annotated[dict, Depends(require_not_readonly)]
