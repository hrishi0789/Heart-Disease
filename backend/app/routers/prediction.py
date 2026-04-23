from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal, get_db
from app.dependencies import get_current_doctor, get_current_patient
from app.models.patient_profile import PatientProfile
from app.models.risk_record import RiskRecord
from app.models.user import User
from app.schemas.patient import PatientFeatures
from app.schemas.prediction import (
    BatchPredictRequest,
    PaginatedRiskRecordsResponse,
    RiskRecordResponse,
    RiskResponse,
)
from app.services.alert_service import check_patient_alerts
from app.services.prediction_service import predict
from app.services.twin_service import update_twin
from app.utils.feature_mapper import add_lifestyle_defaults
from app.utils.response import success_response

router = APIRouter(prefix="/predict", tags=["prediction"])


async def _post_prediction_tasks(patient_id: str, record_id: str) -> None:
    async with AsyncSessionLocal() as session:
        record = (
            await session.execute(select(RiskRecord).where(RiskRecord.id == record_id))
        ).scalar_one_or_none()
        if record is None:
            return
        await check_patient_alerts(session, patient_id)
        await update_twin(session, patient_id, record)


async def _current_patient_profile(db: AsyncSession, user_id: str) -> PatientProfile:
    profile = (
        await db.execute(select(PatientProfile).where(PatientProfile.user_id == user_id))
    ).scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Patient profile is required")
    return profile


@router.post("/risk")
async def predict_risk(
    payload: PatientFeatures,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_patient),
    db: AsyncSession = Depends(get_db),
):
    profile = await _current_patient_profile(db, current_user.id)

    enriched = add_lifestyle_defaults(payload.model_dump())
    result = predict(enriched)

    record = RiskRecord(
        patient_id=profile.id,
        predicted_at=datetime.now(timezone.utc),
        risk_score_raw=result.risk_score_raw,
        risk_score_calibrated=result.risk_score_calibrated,
        risk_label=result.risk_label,
        model_used="stacking",
        shap_values=result.shap_values,
        top_features=result.top_features,
        input_snapshot=enriched,
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)

    background_tasks.add_task(_post_prediction_tasks, profile.id, record.id)

    response = RiskResponse(
        risk_score_raw=result.risk_score_raw,
        risk_score_calibrated=result.risk_score_calibrated,
        risk_label=result.risk_label,
        model_scores=result.model_scores,
        top_features=result.top_features,
        record_id=record.id,
    )
    return success_response(response.model_dump())


@router.post("/batch")
async def predict_batch(
    payload: BatchPredictRequest,
    _: User = Depends(get_current_doctor),
):
    out = []
    for i, item in enumerate(payload.items, start=1):
        result = predict(item.model_dump())
        out.append(
            {
                "risk_score_raw": result.risk_score_raw,
                "risk_score_calibrated": result.risk_score_calibrated,
                "risk_label": result.risk_label,
                "model_scores": result.model_scores,
                "top_features": result.top_features,
                "record_id": f"batch-{i}-{uuid4()}",
            }
        )
    return success_response(out)


@router.get("/history/{patient_id}")
async def prediction_history(
    patient_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: User = Depends(get_current_doctor),
    db: AsyncSession = Depends(get_db),
):
    total = (
        await db.execute(select(func.count(RiskRecord.id)).where(RiskRecord.patient_id == patient_id))
    ).scalar_one()
    rows = (
        await db.execute(
            select(RiskRecord)
            .where(RiskRecord.patient_id == patient_id)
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
