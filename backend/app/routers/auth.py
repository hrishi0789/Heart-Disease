from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.dependencies import get_current_user
from app.models.patient_profile import PatientProfile
from app.models.user import User, UserRole
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.utils.response import error_response, success_response
from app.utils.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_password_hash,
    verify_password,
)
from app.database import get_db

router = APIRouter(prefix="/auth", tags=["auth"])

INVALID_REFRESH_TOKENS: set[str] = set()


@router.post("/register")
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)):
    existing = (await db.execute(select(User).where(User.email == payload.email))).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    user = User(
        email=payload.email,
        hashed_password=get_password_hash(payload.password),
        full_name=payload.full_name,
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    await db.flush()

    if payload.role == UserRole.patient:
        db.add(
            PatientProfile(
                user_id=user.id,
                age=50,
                sex=1,
                cp=0,
                trestbps=120,
                chol=200,
                fbs=0,
                restecg=0,
                thalach=150,
                exang=0,
                oldpeak=1.0,
                slope=1,
                ca=0,
                thal=2,
                height_cm=170,
                weight_kg=70,
                bmi=24.2,
                smoking=False,
                alcohol_intake=False,
                physical_activity=True,
            )
        )

    await db.commit()
    await db.refresh(user)
    return success_response(UserResponse.model_validate(user).model_dump(), "User registered")


@router.post("/login")
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    user = (await db.execute(select(User).where(User.email == payload.email))).scalar_one_or_none()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    access = create_access_token(subject=user.id, role=user.role.value)
    refresh = create_refresh_token(subject=user.id, role=user.role.value)
    return success_response(TokenResponse(access_token=access, refresh_token=refresh).model_dump())


@router.post("/refresh")
async def refresh(payload: RefreshRequest):
    if payload.refresh_token in INVALID_REFRESH_TOKENS:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token invalidated")

    data = decode_token(payload.refresh_token)
    if data.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")

    user_id = data.get("sub")
    role = data.get("role", "patient")
    access = create_access_token(subject=user_id, role=role)
    return success_response({"access_token": access, "token_type": "bearer"})


@router.post("/logout")
async def logout(payload: RefreshRequest):
    INVALID_REFRESH_TOKENS.add(payload.refresh_token)
    return success_response(message="Logged out")


@router.get("/me")
async def me(current_user: User = Depends(get_current_user)):
    return success_response(UserResponse.model_validate(current_user).model_dump())
