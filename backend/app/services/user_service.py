from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select

from app.db.models import User, UserRole, UserStatus
from app.db.postgres import session_scope
from app.services.graph_service import delete_user_node, sync_user_node


def list_users(current_user_id: UUID, current_user_role: str) -> list[dict]:
    """列出用户（superadmin看到所有，普通用户只能看到自己）"""
    with session_scope() as session:
        if current_user_role == "SUPER_ADMIN":
            users = session.execute(
                select(User).order_by(User.created_at.desc())
            ).scalars().all()
        else:
            users = session.execute(
                select(User).where(User.id == current_user_id)
            ).scalars().all()
        
        return [
            {
                "id": str(user.id),
                "username": user.username,
                "role": user.role.value,
                "status": user.status.value,
                "created_at": user.created_at.isoformat(),
            }
            for user in users
        ]


def get_user(user_id: UUID, current_user_id: UUID, current_user_role: str) -> dict:
    """获取用户详情（普通用户只能查看自己）"""
    if current_user_role != "SUPER_ADMIN" and user_id != current_user_id:
        raise HTTPException(status_code=403, detail="只能查看自己的信息")
    
    with session_scope() as session:
        user = session.scalar(select(User).where(User.id == user_id))
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {
            "id": str(user.id),
            "username": user.username,
            "role": user.role.value,
            "status": user.status.value,
            "created_at": user.created_at.isoformat(),
        }


def update_user_password(user_id: UUID, current_user_id: UUID, current_user_role: str, new_password: str) -> dict:
    """修改用户密码（普通用户只能修改自己的密码）"""
    if current_user_role != "SUPER_ADMIN" and user_id != current_user_id:
        raise HTTPException(status_code=403, detail="只能修改自己的密码")
    
    from app.core.security import hash_password
    
    with session_scope() as session:
        user = session.scalar(select(User).where(User.id == user_id))
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        user.password_hash = hash_password(new_password)
        
        return {
            "id": str(user.id),
            "username": user.username,
            "role": user.role.value,
            "status": user.status.value,
            "created_at": user.created_at.isoformat(),
        }


def update_user(user_id: UUID, current_user_id: UUID, current_user_role: str, role: str | None = None, status: str | None = None) -> dict:
    """更新用户信息（仅超级管理员可修改他人信息）"""
    if current_user_role != "SUPER_ADMIN":
        raise HTTPException(status_code=403, detail="只有超级管理员可以修改用户信息")
    
    with session_scope() as session:
        user = session.scalar(select(User).where(User.id == user_id))
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        if role is not None:
            normalized_role = role.upper()
            if normalized_role not in {"USER", "SUPER_ADMIN"}:
                raise HTTPException(status_code=422, detail="Role must be USER or SUPER_ADMIN")
            user.role = UserRole(normalized_role)
        
        if status is not None:
            normalized_status = status.upper()
            if normalized_status not in {"ACTIVE", "DISABLED"}:
                raise HTTPException(status_code=422, detail="Status must be ACTIVE or DISABLED")
            user.status = UserStatus(normalized_status)
        
        return {
            "id": str(user.id),
            "username": user.username,
            "role": user.role.value,
            "status": user.status.value,
            "created_at": user.created_at.isoformat(),
        }


def create_user(current_user_role: str, username: str, password: str, role: str = "USER") -> dict:
    """创建用户（仅超级管理员）"""
    if current_user_role != "SUPER_ADMIN":
        raise HTTPException(status_code=403, detail="只有超级管理员可以创建用户")
    
    from app.core.security import hash_password
    
    normalized_role = role.upper()
    if normalized_role not in {"USER", "SUPER_ADMIN"}:
        raise HTTPException(status_code=422, detail="Role must be USER or SUPER_ADMIN")
    
    with session_scope() as session:
        existing = session.scalar(
            select(User).where(User.username == username)
        )
        if existing:
            raise HTTPException(status_code=409, detail="Username already exists")
        
        user = User(
            username=username,
            password_hash=hash_password(password),
            role=UserRole(normalized_role),
            status=UserStatus.ACTIVE,
        )
        session.add(user)
        session.flush()
        sync_user_node(
            user_id=user.id,
            username=user.username,
            role=user.role.value,
            status=user.status.value,
            created_at=user.created_at,
        )
        
        # 自动添加到共享空间
        _add_user_to_shared_spaces(session, user.id)
        
        return {
            "id": str(user.id),
            "username": user.username,
            "role": user.role.value,
            "status": user.status.value,
            "created_at": user.created_at.isoformat(),
        }


def delete_user(user_id: UUID, current_user_id: UUID, current_user_role: str) -> dict:
    """删除用户（仅超级管理员，且不能删除自己）"""
    if current_user_role != "SUPER_ADMIN":
        raise HTTPException(status_code=403, detail="只有超级管理员可以删除用户")
    
    if user_id == current_user_id:
        raise HTTPException(status_code=400, detail="不能删除自己")
    
    from app.db.postgres import engine
    from sqlalchemy import text
    
    with engine.begin() as conn:
        # 获取用户信息
        result = conn.execute(text("SELECT username FROM public.users WHERE id = :user_id"), {"user_id": str(user_id)})
        user_row = result.first()
        if not user_row:
            raise HTTPException(status_code=404, detail="User not found")
        username = user_row[0]
        
        # 获取该用户拥有的空间
        result = conn.execute(
            text("SELECT id, name FROM public.spaces WHERE owner_id = :user_id AND status = 'ACTIVE'"),
            {"user_id": str(user_id)}
        )
        owned_spaces = result.fetchall()
        
        # 归档所有拥有的空间，并将 owner_id 转移给当前用户
        archived_spaces = []
        for space_id, space_name in owned_spaces:
            # 删除空间的所有成员关系
            conn.execute(
                text("DELETE FROM public.space_members WHERE space_id = :space_id"),
                {"space_id": str(space_id)}
            )
            # 转移 owner_id 并归档空间
            conn.execute(
                text("UPDATE public.spaces SET owner_id = :new_owner, status = 'ARCHIVED' WHERE id = :space_id"),
                {"new_owner": str(current_user_id), "space_id": str(space_id)}
            )
            archived_spaces.append(space_name)
        
        # 删除该用户的所有成员关系
        conn.execute(
            text("DELETE FROM public.space_members WHERE user_id = :user_id"),
            {"user_id": str(user_id)}
        )
        
        # 删除用户
        conn.execute(
            text("DELETE FROM public.users WHERE id = :user_id"),
            {"user_id": str(user_id)}
        )

    delete_user_node(user_id)
    
    return {
        "deleted_user": username,
        "deleted_spaces": archived_spaces,
        "spaces_count": len(archived_spaces),
    }


def _add_user_to_shared_spaces(session, user_id: UUID) -> None:
    """将用户添加到所有共享空间"""
    from app.db.models import Space, SpaceMember, SpaceStatus
    
    shared_spaces = session.execute(
        select(Space).where(Space.is_shared == True, Space.status == SpaceStatus.ACTIVE)
    ).scalars().all()
    
    for space in shared_spaces:
        existing = session.scalar(
            select(SpaceMember).where(
                SpaceMember.space_id == space.id,
                SpaceMember.user_id == user_id,
            )
        )
        if not existing:
            member = SpaceMember(
                user_id=user_id,
                space_id=space.id,
                role="ADMIN",
                status="ACTIVE",
            )
            session.add(member)


def sync_shared_space_members(current_user_role: str) -> dict:
    """同步所有用户到共享空间"""
    if current_user_role != "SUPER_ADMIN":
        raise HTTPException(status_code=403, detail="只有超级管理员可以同步共享空间")
    
    from app.db.models import Space, SpaceMember, SpaceStatus
    
    with session_scope() as session:
        users = session.execute(
            select(User).where(User.status == UserStatus.ACTIVE)
        ).scalars().all()
        
        shared_spaces = session.execute(
            select(Space).where(Space.is_shared == True, Space.status == SpaceStatus.ACTIVE)
        ).scalars().all()
        
        added_count = 0
        
        for user in users:
            for space in shared_spaces:
                existing = session.scalar(
                    select(SpaceMember).where(
                        SpaceMember.space_id == space.id,
                        SpaceMember.user_id == user.id,
                    )
                )
                if not existing:
                    member = SpaceMember(
                        user_id=user.id,
                        space_id=space.id,
                        role="ADMIN",
                        status="ACTIVE",
                    )
                    session.add(member)
                    added_count += 1
        
        return {
            "users_count": len(users),
            "shared_spaces_count": len(shared_spaces),
            "members_added": added_count,
        }
