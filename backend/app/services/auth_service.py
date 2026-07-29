from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from fastapi import HTTPException

from app.core.security import create_access_token, hash_password, verify_password
from app.db.models import User, UserRole, UserStatus
from app.db.postgres import session_scope
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services.graph_service import sync_user_node


def register_user(payload: RegisterRequest) -> dict:
    with session_scope() as session:
        user = User(
            username=payload.username,
            password_hash=hash_password(payload.password),
            role=UserRole.USER,
            status=UserStatus.ACTIVE,
        )
        session.add(user)
        try:
            session.flush()
        except IntegrityError as exc:
            raise HTTPException(status_code=409, detail="Username already exists") from exc
        
        # 自动添加到共享空间
        from app.services.user_service import _add_user_to_shared_spaces
        _add_user_to_shared_spaces(session, user.id)
        sync_user_node(
            user_id=user.id,
            username=user.username,
            role=user.role.value,
            status=user.status.value,
            created_at=user.created_at,
        )
        
        return {
            "id": user.id,
            "username": user.username,
            "role": user.role.value,
            "status": user.status.value,
            "created_at": user.created_at,
        }


def login_user(payload: LoginRequest) -> dict:
    with session_scope() as session:
        user = session.scalar(select(User).where(User.username == payload.username, User.status == UserStatus.ACTIVE))
        if not user or not verify_password(payload.password, user.password_hash):
            raise HTTPException(status_code=401, detail="Invalid username or password")
        return {"access_token": create_access_token(user.id), "token_type": "bearer"}
