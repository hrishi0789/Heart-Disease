from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_doctor, get_current_patient
from app.models.alert import Alert
from app.models.patient_profile import PatientProfile
from app.models.user import User
from app.schemas.alert import AlertCheckRequest
from app.services.alert_service import check_patient_alerts
from app.utils.response import success_response

router = APIRouter(prefix="/alerts", tags=["alerts"])


async def _my_patient_id(db: AsyncSession, user_id: str) -> str:
    profile = (
        await db.execute(select(PatientProfile).where(PatientProfile.user_id == user_id))
    ).scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile not found")
    return profile.id


@router.get("/me")
async def my_alerts(
    current_user: User = Depends(get_current_patient), db: AsyncSession = Depends(get_db)
):
    patient_id = await _my_patient_id(db, current_user.id)
    rows = (
        await db.execute(select(Alert).where(Alert.patient_id == patient_id).order_by(Alert.triggered_at.desc()))
    ).scalars().all()
    return success_response([{
        "id": a.id,
        "patient_id": a.patient_id,
        "triggered_at": a.triggered_at,
        "feature": a.feature,
        "current_value": a.current_value,
        "z_score": a.z_score,
        "severity": a.severity.value if hasattr(a.severity, "value") else str(a.severity),
        "suggestion": a.suggestion,
        "is_acknowledged": a.is_acknowledged,
    } for a in rows])


@router.get("/me/active")
async def my_active_alerts(
    current_user: User = Depends(get_current_patient), db: AsyncSession = Depends(get_db)
):
    patient_id = await _my_patient_id(db, current_user.id)
    rows = (
        await db.execute(
            select(Alert).where(Alert.patient_id == patient_id, Alert.is_acknowledged.is_(False)).order_by(Alert.triggered_at.desc())
        )
    ).scalars().all()
    return success_response([{
        "id": a.id,
        "patient_id": a.patient_id,
        "triggered_at": a.triggered_at,
        "feature": a.feature,
        "current_value": a.current_value,
        "z_score": a.z_score,
        "severity": a.severity.value if hasattr(a.severity, "value") else str(a.severity),
        "suggestion": a.suggestion,
        "is_acknowledged": a.is_acknowledged,
    } for a in rows])


@router.patch("/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: str,
    current_user: User = Depends(get_current_patient),
    db: AsyncSession = Depends(get_db),
):
    patient_id = await _my_patient_id(db, current_user.id)
    alert = (
        await db.execute(select(Alert).where(Alert.id == alert_id, Alert.patient_id == patient_id))
    ).scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")
    alert.is_acknowledged = True
    await db.commit()
    return success_response(message="Alert acknowledged")


@router.get("/{patient_id}")
async def doctor_patient_alerts(
    patient_id: str,
    _: User = Depends(get_current_doctor),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(select(Alert).where(Alert.patient_id == patient_id).order_by(Alert.triggered_at.desc()))
    ).scalars().all()
    return success_response([{
        "id": a.id,
        "patient_id": a.patient_id,
        "triggered_at": a.triggered_at,
        "feature": a.feature,
        "current_value": a.current_value,
        "z_score": a.z_score,
        "severity": a.severity.value if hasattr(a.severity, "value") else str(a.severity),
        "suggestion": a.suggestion,
        "is_acknowledged": a.is_acknowledged,
    } for a in rows])


@router.post("/check")
async def manual_check(
    payload: AlertCheckRequest,
    _: User = Depends(get_current_doctor),
    db: AsyncSession = Depends(get_db),
):
    created = await check_patient_alerts(db, payload.patient_id)
    return success_response({"created_alerts": len(created)})
