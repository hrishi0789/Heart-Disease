from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_doctor, get_current_patient
from app.models.digital_twin import DigitalTwin
from app.models.patient_profile import PatientProfile
from app.models.user import User
from app.schemas.twin import TwinUpdateRequest
from app.services.twin_service import _default_twin_state, get_trend
from app.utils.response import success_response

router = APIRouter(prefix="/twin", tags=["twin"])


async def _my_patient_id(db: AsyncSession, user_id: str) -> str:
    p = (await db.execute(select(PatientProfile).where(PatientProfile.user_id == user_id))).scalar_one_or_none()
    if not p:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile not found")
    return p.id


async def _get_or_create_twin(db: AsyncSession, patient_id: str) -> DigitalTwin:
    twin = (await db.execute(select(DigitalTwin).where(DigitalTwin.patient_id == patient_id))).scalar_one_or_none()
    if twin is not None:
        return twin

    profile = (await db.execute(select(PatientProfile).where(PatientProfile.id == patient_id))).scalar_one_or_none()
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile not found")

    twin = DigitalTwin(
        patient_id=patient_id,
        twin_state=_default_twin_state(profile),
        risk_history=[],
        simulation_horizon=0,
    )
    db.add(twin)
    await db.commit()
    await db.refresh(twin)
    return twin


@router.get("/me")
async def get_my_twin(
    current_user: User = Depends(get_current_patient), db: AsyncSession = Depends(get_db)
):
    patient_id = await _my_patient_id(db, current_user.id)
    twin = await _get_or_create_twin(db, patient_id)
    return success_response(
        {
            "id": twin.id,
            "patient_id": twin.patient_id,
            "twin_state": twin.twin_state,
            "risk_history": twin.risk_history,
            "last_updated": twin.last_updated,
            "simulation_horizon": twin.simulation_horizon,
        }
    )


@router.post("/me/update")
async def update_my_twin(
    payload: TwinUpdateRequest,
    current_user: User = Depends(get_current_patient),
    db: AsyncSession = Depends(get_db),
):
    patient_id = await _my_patient_id(db, current_user.id)
    twin = await _get_or_create_twin(db, patient_id)
    state = dict(twin.twin_state or {})
    state.update(payload.updates)
    twin.twin_state = state
    await db.commit()
    await db.refresh(twin)
    return success_response({"id": twin.id, "twin_state": twin.twin_state})


@router.get("/me/history")
async def my_twin_history(
    current_user: User = Depends(get_current_patient), db: AsyncSession = Depends(get_db)
):
    patient_id = await _my_patient_id(db, current_user.id)
    twin = (await db.execute(select(DigitalTwin).where(DigitalTwin.patient_id == patient_id))).scalar_one_or_none()
    return success_response(twin.risk_history if twin else [])


@router.get("/me/trend")
async def my_twin_trend(
    current_user: User = Depends(get_current_patient), db: AsyncSession = Depends(get_db)
):
    patient_id = await _my_patient_id(db, current_user.id)
    return success_response(await get_trend(db, patient_id))


@router.delete("/me/history")
async def clear_my_twin_history(
    current_user: User = Depends(get_current_patient), db: AsyncSession = Depends(get_db)
):
    patient_id = await _my_patient_id(db, current_user.id)
    twin = await _get_or_create_twin(db, patient_id)
    twin.risk_history = []
    await db.commit()
    return success_response(message="Twin history cleared")


@router.get("/{patient_id}")
async def get_twin_by_patient(
    patient_id: str,
    _: User = Depends(get_current_doctor),
    db: AsyncSession = Depends(get_db),
):
    twin = await _get_or_create_twin(db, patient_id)
    return success_response(
        {
            "id": twin.id,
            "patient_id": twin.patient_id,
            "twin_state": twin.twin_state,
            "risk_history": twin.risk_history,
            "last_updated": twin.last_updated,
            "simulation_horizon": twin.simulation_horizon,
        }
    )
