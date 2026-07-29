from __future__ import annotations

import hashlib
import hmac
import os
from datetime import UTC, datetime, timedelta
from uuid import UUID

import bcrypt
import jwt
from fastapi import HTTPException

from app.core.settings import Settings, get_settings


def hash_password(password: str) -> str:
    """使用 bcrypt 哈希密码"""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(password: str, encoded: str) -> bool:
    """验证密码，支持 bcrypt 和 pbkdf2 格式"""
    # bcrypt 格式以 $2b$ 或 $2a$ 开头
    if encoded.startswith("$2b$") or encoded.startswith("$2a$") or encoded.startswith("$2y$"):
        return bcrypt.checkpw(password.encode("utf-8"), encoded.encode("utf-8"))
    
    # PBKDF2 格式
    if encoded.startswith("pbkdf2_sha256$"):
        scheme, salt_hex, hash_hex = encoded.split("$", 2)
        derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 600000)
        return hmac.compare_digest(derived.hex(), hash_hex)
    
    raise ValueError("Unsupported password scheme")


def create_access_token(user_id: UUID, settings: Settings | None = None) -> str:
    active_settings = settings or get_settings()
    expires_at = datetime.now(UTC) + timedelta(minutes=active_settings.access_token_minutes)
    payload = {"sub": str(user_id), "exp": expires_at}
    return jwt.encode(payload, active_settings.jwt_secret, algorithm=active_settings.jwt_algorithm)


def decode_access_token(token: str, settings: Settings | None = None) -> UUID:
    active_settings = settings or get_settings()
    try:
        payload = jwt.decode(token, active_settings.jwt_secret, algorithms=[active_settings.jwt_algorithm])
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=401, detail="Token expired") from exc
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid token") from exc
    return UUID(payload["sub"])
