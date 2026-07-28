from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import CurrentUser
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from app.services.auth_service import login_user, register_user


router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=201)
def register(payload: RegisterRequest) -> dict:
    return register_user(payload)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest) -> dict:
    return login_user(payload)


@router.get("/me", response_model=UserResponse)
def me(user: CurrentUser) -> dict:
    return user
