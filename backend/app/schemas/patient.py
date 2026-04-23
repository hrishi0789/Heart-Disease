from __future__ import annotations

from typing import Any
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.auth import UserResponse


class PatientFeatures(BaseModel):
    age: int
    sex: int
    cp: int
    trestbps: float
    chol: float
    fbs: int
    restecg: int
    thalach: float
    exang: int
    oldpeak: float
    slope: int
    ca: int
    thal: int

    height_cm: float | None = None
    weight_kg: float | None = None
    bmi: float | None = None
    smoking: bool | None = None
    alcohol_intake: bool | None = None
    physical_activity: bool | None = None


class PatientProfileRequest(PatientFeatures):
    pass


class PatientProfileResponse(PatientFeatures):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime


class PaginatedPatientsResponse(BaseModel):
    items: list[PatientProfileResponse]
    total: int
    page: int
    page_size: int


class DoctorCreatePatientRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=255)
    password: str | None = Field(default=None, min_length=8, max_length=128)
    profile: PatientProfileRequest | None = None


class DoctorCreatePatientResponse(BaseModel):
    user: UserResponse
    profile: PatientProfileResponse
    temporary_password: str | None = None


class DoctorUploadPatientJsonRequest(BaseModel):
    payload: dict[str, Any]
