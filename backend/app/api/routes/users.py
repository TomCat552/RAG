from __future__ import annotations

from fastapi import APIRouter, Response
from uuid import UUID

from app.api.deps import CurrentUser
from app.schemas.user import UserCreateRequest, UserListResponse, UserPasswordUpdateRequest, UserResponse, UserUpdateRequest
from app.services.user_service import create_user, delete_user, get_user, list_users, sync_shared_space_members, update_user, update_user_password


router = APIRouter()


@router.get("", response_model=list[UserResponse])
def list_users_endpoint(user: CurrentUser) -> list[dict]:
    """列出用户（superadmin看到所有，普通用户只能看到自己）"""
    return list_users(user["id"], user["role"])


@router.get("/{user_id}", response_model=UserResponse)
def get_user_endpoint(user_id: UUID, user: CurrentUser) -> dict:
    """获取用户详情（普通用户只能查看自己）"""
    return get_user(user_id, user["id"], user["role"])


@router.post("", response_model=UserResponse, status_code=201)
def create_user_endpoint(payload: UserCreateRequest, user: CurrentUser) -> dict:
    """创建用户（仅超级管理员）"""
    return create_user(user["role"], payload.username, payload.password, payload.role)


@router.put("/{user_id}", response_model=UserResponse)
def update_user_endpoint(user_id: UUID, payload: UserUpdateRequest, user: CurrentUser) -> dict:
    """更新用户信息（仅超级管理员可修改他人信息）"""
    return update_user(user_id, user["id"], user["role"], payload.role, payload.status)


@router.put("/{user_id}/password")
def update_password_endpoint(user_id: UUID, payload: UserPasswordUpdateRequest, user: CurrentUser) -> dict:
    """修改用户密码（普通用户只能修改自己的密码）"""
    return update_user_password(user_id, user["id"], user["role"], payload.new_password)


@router.delete("/{user_id}")
def delete_user_endpoint(user_id: UUID, user: CurrentUser) -> dict:
    """删除用户（仅超级管理员，且不能删除自己）"""
    return delete_user(user_id, user["id"], user["role"])


@router.post("/sync-shared-spaces")
def sync_shared_spaces_endpoint(user: CurrentUser) -> dict:
    """同步所有用户到共享空间（仅超级管理员）"""
    return sync_shared_space_members(user["role"])
