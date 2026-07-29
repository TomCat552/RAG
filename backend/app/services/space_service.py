from __future__ import annotations

import logging
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import select, or_, text

from app.db.models import Document, DocumentGraphEntity, DocumentGraphRelation, Space, SpaceMember, SpaceStatus, User, UserRole, UserStatus
from app.db.postgres import create_tenant_schema_with_connection, engine, session_scope
from app.services.graph_service import delete_membership, delete_space_node, sync_membership, sync_space_node

logger = logging.getLogger(__name__)


def build_schema_name(space_id: UUID, is_shared: bool = False) -> str:
    prefix = "shared" if is_shared else "space"
    return f"{prefix}_{space_id.hex[:12]}"


def create_space(owner_id: UUID, name: str, is_shared: bool = False) -> dict:
    space_id = uuid4()
    schema_name = build_schema_name(space_id, is_shared)
    with session_scope() as session:
        space = Space(
            id=space_id,
            name=name,
            schema_name=schema_name,
            owner_id=owner_id,
            is_shared=is_shared,
            status=SpaceStatus.ACTIVE,
        )
        member = SpaceMember(user_id=owner_id, space_id=space_id, role="ADMIN", status="ACTIVE")
        session.add(space)
        session.add(member)
        session.flush()
        create_tenant_schema_with_connection(session.connection(), schema_name)
        sync_space_node(
            space_id=space.id,
            name=space.name,
            owner_id=space.owner_id,
            schema_name=space.schema_name,
            is_shared=space.is_shared,
            status=space.status.value,
            created_at=space.created_at,
        )
        sync_membership(
            user_id=member.user_id,
            space_id=member.space_id,
            role=member.role,
            status=member.status,
            assigned_at=member.assigned_at,
        )
        result = {
            "id": space.id,
            "name": space.name,
            "owner_id": space.owner_id,
            "is_shared": space.is_shared,
            "status": space.status.value,
            "role": "ADMIN",
            "created_at": space.created_at,
        }
    return result


def list_spaces(user_id: UUID) -> list[dict]:
    with session_scope() as session:
        # 检查是否是超级管理员
        from app.db.models import User, UserRole
        user = session.scalar(select(User).where(User.id == user_id))
        is_superadmin = user and user.role == UserRole.SUPER_ADMIN
        
        if is_superadmin:
            # 超级管理员可以看到所有空间
            spaces = session.execute(
                select(Space)
                .where(Space.status == SpaceStatus.ACTIVE)
                .order_by(Space.created_at.desc())
            ).scalars().all()
            
            return [
                {
                    "id": space.id,
                    "name": space.name,
                    "owner_id": space.owner_id,
                    "is_shared": space.is_shared,
                    "status": space.status.value,
                    "role": "ADMIN",
                    "created_at": space.created_at,
                }
                for space in spaces
            ]
        
        # 普通用户：获取用户自己的空间 + 所有共享空间
        rows = session.execute(
            select(Space, SpaceMember.role)
            .outerjoin(SpaceMember, (SpaceMember.space_id == Space.id) & (SpaceMember.user_id == user_id))
            .where(
                Space.status == SpaceStatus.ACTIVE,
                or_(
                    Space.is_shared == True,  # 共享空间对所有人可见
                    SpaceMember.user_id == user_id,  # 用户自己的空间
                )
            )
            .order_by(Space.is_shared.desc(), Space.created_at.desc())
        ).all()
        
        result = []
        for space, role in rows:
            # 共享空间所有用户都是管理员
            if space.is_shared:
                role = "ADMIN"
            result.append({
                "id": space.id,
                "name": space.name,
                "owner_id": space.owner_id,
                "is_shared": space.is_shared,
                "status": space.status.value,
                "role": role,
                "created_at": space.created_at,
            })
        return result


def get_space_access(user_id: UUID, space_id: UUID) -> dict:
    with session_scope() as session:
        # 先检查用户是否是超级管理员
        from app.db.models import User, UserRole
        user = session.scalar(select(User).where(User.id == user_id))
        is_superadmin = user and user.role == UserRole.SUPER_ADMIN
        
        # 先检查是否是共享空间
        space = session.scalar(
            select(Space).where(Space.id == space_id, Space.status == SpaceStatus.ACTIVE)
        )
        if not space:
            raise HTTPException(status_code=404, detail="Space not found")
        
        # 超级管理员可以访问所有空间，且拥有管理员权限
        if is_superadmin:
            return {
                "space_id": space.id,
                "schema_name": space.schema_name,
                "role": "ADMIN",
                "owner_id": space.owner_id,
                "is_shared": space.is_shared,
            }
        
        # 如果是共享空间，所有用户都有管理员权限
        if space.is_shared:
            return {
                "space_id": space.id,
                "schema_name": space.schema_name,
                "role": "ADMIN",
                "owner_id": space.owner_id,
                "is_shared": True,
            }
        
        # 非共享空间需要成员关系
        row = session.execute(
            select(Space, SpaceMember.role)
            .join(SpaceMember, SpaceMember.space_id == Space.id)
            .where(
                Space.id == space_id,
                Space.status == SpaceStatus.ACTIVE,
                SpaceMember.user_id == user_id,
                SpaceMember.status == "ACTIVE",
            )
        ).first()
        if not row:
            raise HTTPException(status_code=404, detail="Space not found or access denied")
        space, role = row
        return {
            "space_id": space.id,
            "schema_name": space.schema_name,
            "role": role,
            "owner_id": space.owner_id,
            "is_shared": False,
        }


def list_shared_spaces() -> list[dict]:
    """列出所有共享空间"""
    with session_scope() as session:
        spaces = session.execute(
            select(Space)
            .where(Space.is_shared == True, Space.status == SpaceStatus.ACTIVE)
            .order_by(Space.created_at.desc())
        ).scalars().all()
        
        return [
            {
                "id": space.id,
                "name": space.name,
                "owner_id": space.owner_id,
                "is_shared": space.is_shared,
                "status": space.status.value,
                "created_at": space.created_at,
            }
            for space in spaces
        ]


def list_members(space_id: UUID) -> list[dict]:
    with session_scope() as session:
        rows = session.execute(
            select(SpaceMember, User.username)
            .join(User, User.id == SpaceMember.user_id)
            .where(SpaceMember.space_id == space_id)
            .order_by(SpaceMember.assigned_at.asc())
        ).all()
        return [
            {
                "user_id": str(member.user_id),
                "username": username,
                "role": member.role,
                "status": member.status,
                "assigned_at": member.assigned_at,
            }
            for member, username in rows
        ]


def add_member_by_username(space_id: UUID, username: str, role: str) -> dict:
    normalized_role = role.upper()
    if normalized_role not in {"ADMIN", "MEMBER", "READONLY"}:
        raise HTTPException(status_code=422, detail="Role must be ADMIN, MEMBER or READONLY")

    with session_scope() as session:
        user = session.scalar(
            select(User).where(User.username == username, User.status == UserStatus.ACTIVE)
        )
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        member = session.scalar(
            select(SpaceMember).where(SpaceMember.space_id == space_id, SpaceMember.user_id == user.id)
        )
        if member:
            member.role = normalized_role
            member.status = "ACTIVE"
        else:
            member = SpaceMember(user_id=user.id, space_id=space_id, role=normalized_role, status="ACTIVE")
            session.add(member)
        session.flush()
        sync_membership(
            user_id=member.user_id,
            space_id=member.space_id,
            role=member.role,
            status=member.status,
            assigned_at=member.assigned_at,
        )
        return {
            "user_id": str(user.id),
            "username": user.username,
            "role": member.role,
            "status": member.status,
            "assigned_at": member.assigned_at,
        }


def update_member_role(space_id: UUID, user_id: UUID, new_role: str) -> dict:
    """修改成员角色"""
    normalized_role = new_role.upper()
    if normalized_role not in {"ADMIN", "MEMBER", "READONLY"}:
        raise HTTPException(status_code=422, detail="Role must be ADMIN, MEMBER or READONLY")

    with session_scope() as session:
        member = session.scalar(
            select(SpaceMember).where(
                SpaceMember.space_id == space_id,
                SpaceMember.user_id == user_id,
                SpaceMember.status == "ACTIVE",
            )
        )
        if not member:
            raise HTTPException(status_code=404, detail="Member not found")

        # 不能修改自己的角色
        # if member.user_id == current_user_id:
        #     raise HTTPException(status_code=400, detail="Cannot modify your own role")

        member.role = normalized_role
        session.flush()
        sync_membership(
            user_id=member.user_id,
            space_id=member.space_id,
            role=member.role,
            status=member.status,
            assigned_at=member.assigned_at,
        )

        # 获取用户名
        user = session.scalar(select(User).where(User.id == user_id))
        return {
            "user_id": str(member.user_id),
            "username": user.username if user else "Unknown",
            "role": member.role,
            "status": member.status,
            "assigned_at": member.assigned_at,
        }


def remove_member(space_id: UUID, user_id: UUID) -> None:
    """移除成员"""
    with session_scope() as session:
        # 检查是否是空间所有者
        space = session.scalar(select(Space).where(Space.id == space_id))
        if space and space.owner_id == user_id:
            raise HTTPException(status_code=400, detail="Cannot remove space owner")

        member = session.scalar(
            select(SpaceMember).where(
                SpaceMember.space_id == space_id,
                SpaceMember.user_id == user_id,
                SpaceMember.status == "ACTIVE",
            )
        )
        if not member:
            raise HTTPException(status_code=404, detail="Member not found")

        delete_membership(user_id, space_id)
        session.delete(member)


def delete_space(space_id: UUID, user_id: UUID) -> None:
    """删除空间及其所有数据"""
    with session_scope() as session:
        # 验证空间存在且用户是管理员
        space = session.scalar(
            select(Space).where(Space.id == space_id, Space.status == SpaceStatus.ACTIVE)
        )
        if not space:
            raise HTTPException(status_code=404, detail="Space not found")

        user = session.scalar(select(User).where(User.id == user_id))
        is_superadmin = user and user.role == UserRole.SUPER_ADMIN
        
        # 检查权限：超级管理员、空间所有者或 ADMIN 角色
        member = None
        if not is_superadmin:
            member = session.scalar(
                select(SpaceMember).where(
                    SpaceMember.space_id == space_id,
                    SpaceMember.user_id == user_id,
                    SpaceMember.role == "ADMIN",
                    SpaceMember.status == "ACTIVE",
                )
            )
        if not is_superadmin and not member and space.owner_id != user_id:
            raise HTTPException(status_code=403, detail="Only admin can delete space")
        
        schema_name = space.schema_name
        
        # 删除租户 schema 中的所有数据
        try:
            with engine.connect() as conn:
                conn.execute(text(f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE'))
                conn.commit()
        except Exception as e:
            logger.warning("Failed to drop schema %s: %s", schema_name, e)
        
        # 删除文档记录
        session.execute(
            text("DELETE FROM public.document_graph_relations WHERE space_id = :space_id"),
            {"space_id": str(space_id)}
        )
        session.execute(
            text("DELETE FROM public.document_graph_entities WHERE space_id = :space_id"),
            {"space_id": str(space_id)}
        )
        session.execute(
            text("DELETE FROM public.documents WHERE space_id = :space_id"),
            {"space_id": str(space_id)}
        )
        
        # 删除成员记录
        session.execute(
            text("DELETE FROM public.space_members WHERE space_id = :space_id"),
            {"space_id": str(space_id)}
        )

        delete_space_node(space_id)
        
        # 删除空间记录
        session.delete(space)
