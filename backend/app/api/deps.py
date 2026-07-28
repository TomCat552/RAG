from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header, HTTPException
from sqlalchemy import select

from app.core.security import decode_access_token
from app.db.models import User, UserStatus
from app.db.postgres import session_scope


def get_current_user(authorization: Annotated[str | None, Header()] = None) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.removeprefix("Bearer ").strip()
    user_id = decode_access_token(token)
    with session_scope() as session:
        user = session.scalar(select(User).where(User.id == user_id, User.status == UserStatus.ACTIVE))
        if not user:
            raise HTTPException(status_code=401, detail="User not found or inactive")
        return {
            "id": user.id,
            "username": user.username,
            "role": user.role.value,
            "status": user.status.value,
            "created_at": user.created_at,
        }


CurrentUser = Annotated[dict, Depends(get_current_user)]
