from __future__ import annotations

import secrets
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_doctor, get_current_patient
from app.models.patient_profile import PatientProfile
from app.models.risk_record import RiskRecord
from app.models.user import User, UserRole
from app.schemas.auth import UserResponse
from app.schemas.patient import (
    DoctorCreatePatientRequest,
    DoctorCreatePatientResponse,
    DoctorUploadPatientJsonRequest,
    PaginatedPatientsResponse,
    PatientProfileRequest,
    PatientProfileResponse,
)
from app.schemas.prediction import PaginatedRiskRecordsResponse, RiskRecordResponse
from app.utils.response import success_response
from app.utils.security import get_password_hash

router = APIRouter(prefix="/patients", tags=["patients"])


def _default_profile_data() -> dict[str, Any]:
    return {
        "age": 50,
        "sex": 1,
        "cp": 0,
        "trestbps": 120,
        "chol": 200,
        "fbs": 0,
        "restecg": 0,
        "thalach": 150,
        "exang": 0,
        "oldpeak": 1.0,
        "slope": 1,
        "ca": 0,
        "thal": 2,
        "height_cm": 170,
        "weight_kg": 70,
        "bmi": 24.2,
        "smoking": False,
        "alcohol_intake": False,
        "physical_activity": True,
    }


def _generate_temporary_password() -> str:
    return f"Temp{secrets.token_urlsafe(9)}1!"


def _build_doctor_create_payload_from_upload(raw_payload: dict[str, Any]) -> DoctorCreatePatientRequest:
    user_block = raw_payload.get("user")
    if isinstance(user_block, dict):
        email = user_block.get("email")
        full_name = user_block.get("full_name") or user_block.get("name")
        password = user_block.get("password")
    else:
        email = raw_payload.get("email")
        full_name = raw_payload.get("full_name") or raw_payload.get("name")
        password = raw_payload.get("password")

    profile_block = raw_payload.get("profile")
    if not isinstance(profile_block, dict):
        profile_block = raw_payload

    profile = PatientProfileRequest.model_validate(profile_block)
    return DoctorCreatePatientRequest(
        email=email,
        full_name=full_name,
        password=password,
        profile=profile,
    )


async def _create_patient_with_profile(
    payload: DoctorCreatePatientRequest, db: AsyncSession
) -> tuple[User, PatientProfile, str | None]:
    existing = (await db.execute(select(User).where(User.email == payload.email))).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    temporary_password = None
    password = payload.password
    if password is None:
        temporary_password = _generate_temporary_password()
        password = temporary_password

    user = User(
        email=payload.email,
        hashed_password=get_password_hash(password),
        full_name=payload.full_name,
        role=UserRole.patient,
        is_active=True,
    )
    db.add(user)
    await db.flush()

    profile_data = payload.profile.model_dump() if payload.profile else _default_profile_data()
    profile = PatientProfile(user_id=user.id, **profile_data)
    db.add(profile)

    await db.commit()
    await db.refresh(user)
    await db.refresh(profile)
    return user, profile, temporary_password


@router.get("/me")
async def get_my_profile(
    current_user: User = Depends(get_current_patient), db: AsyncSession = Depends(get_db)
):
    profile = (
        await db.execute(select(PatientProfile).where(PatientProfile.user_id == current_user.id))
    ).scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return success_response(PatientProfileResponse.model_validate(profile).model_dump())


@router.post("/me")
async def upsert_my_profile(
    payload: PatientProfileRequest,
    current_user: User = Depends(get_current_patient),
    db: AsyncSession = Depends(get_db),
):
    profile = (
        await db.execute(select(PatientProfile).where(PatientProfile.user_id == current_user.id))
    ).scalar_one_or_none()

    if profile is None:
        profile = PatientProfile(user_id=current_user.id, **payload.model_dump())
        db.add(profile)
    else:
        for k, v in payload.model_dump().items():
            setattr(profile, k, v)

    await db.commit()
    await db.refresh(profile)
    return success_response(PatientProfileResponse.model_validate(profile).model_dump(), "Profile saved")


@router.post("/doctor/create")
async def doctor_create_patient(
    payload: DoctorCreatePatientRequest,
    _: User = Depends(get_current_doctor),
    db: AsyncSession = Depends(get_db),
):
    user, profile, temporary_password = await _create_patient_with_profile(payload, db)
    response = DoctorCreatePatientResponse(
        user=UserResponse.model_validate(user),
        profile=PatientProfileResponse.model_validate(profile),
        temporary_password=temporary_password,
    )
    return success_response(response.model_dump(), "Patient account created")


@router.post("/doctor/upload-json")
async def doctor_upload_patient_json(
    payload: DoctorUploadPatientJsonRequest,
    _: User = Depends(get_current_doctor),
    db: AsyncSession = Depends(get_db),
):
    try:
        create_payload = _build_doctor_create_payload_from_upload(payload.payload)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": "Invalid JSON payload for patient onboarding", "errors": exc.errors()},
        ) from exc

    user, profile, temporary_password = await _create_patient_with_profile(create_payload, db)
    response = DoctorCreatePatientResponse(
        user=UserResponse.model_validate(user),
        profile=PatientProfileResponse.model_validate(profile),
        temporary_password=temporary_password,
    )
    return success_response(response.model_dump(), "Patient account created from JSON")


@router.put("/doctor/{patient_id}/profile")
async def doctor_upsert_patient_profile(
    patient_id: str,
    payload: PatientProfileRequest,
    _: User = Depends(get_current_doctor),
    db: AsyncSession = Depends(get_db),
):
    profile = (
        await db.execute(select(PatientProfile).where(PatientProfile.id == patient_id))
    ).scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    for k, v in payload.model_dump().items():
        setattr(profile, k, v)

    await db.commit()
    await db.refresh(profile)
    return success_response(PatientProfileResponse.model_validate(profile).model_dump(), "Profile updated")


@router.get("/{patient_id}")
async def get_patient_by_id(
    patient_id: str,
    _: User = Depends(get_current_doctor),
    db: AsyncSession = Depends(get_db),
):
    profile = (
        await db.execute(select(PatientProfile).where(PatientProfile.id == patient_id))
    ).scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    return success_response(PatientProfileResponse.model_validate(profile).model_dump())


@router.get("")
async def list_patients(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: User = Depends(get_current_doctor),
    db: AsyncSession = Depends(get_db),
):
    total = (await db.execute(select(func.count(PatientProfile.id)))).scalar_one()
    rows = (
        await db.execute(
            select(PatientProfile)
            .offset((page - 1) * page_size)
            .limit(page_size)
            .order_by(PatientProfile.created_at.desc())
        )
    ).scalars().all()

    payload = PaginatedPatientsResponse(
        items=[PatientProfileResponse.model_validate(x) for x in rows],
        total=int(total),
        page=page,
        page_size=page_size,
    )
    return success_response(payload.model_dump())


@router.get("/me/history")
async def my_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_patient),
    db: AsyncSession = Depends(get_db),
):
    profile = (
        await db.execute(select(PatientProfile).where(PatientProfile.user_id == current_user.id))
    ).scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")

    total = (
        await db.execute(select(func.count(RiskRecord.id)).where(RiskRecord.patient_id == profile.id))
    ).scalar_one()
    rows = (
        await db.execute(
            select(RiskRecord)
            .where(RiskRecord.patient_id == profile.id)
            .order_by(RiskRecord.predicted_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()

    payload = PaginatedRiskRecordsResponse(
        items=[RiskRecordResponse.model_validate(x) for x in rows],
        total=int(total),
        page=page,
        page_size=page_size,
    )
    return success_response(payload.model_dump())


@router.delete("/me")
async def soft_delete_my_account(
    current_user: User = Depends(get_current_patient), db: AsyncSession = Depends(get_db)
):
    current_user.is_active = False
    await db.commit()
    return success_response(message="Account deactivated")
