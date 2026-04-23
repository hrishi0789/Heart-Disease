from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_patient
from app.models.risk_record import RiskRecord
from app.models.user import User
from app.services.causal_service import counterfactual_effect, get_causal_dag_payload
from app.utils.response import success_response

router = APIRouter(prefix="/causal", tags=["causal"])


@router.get("/dag")
async def causal_dag(_: User = Depends(get_current_patient)):
    return success_response(get_causal_dag_payload())


@router.post("/counterfactual")
async def causal_counterfactual(
    payload: dict,
    _: User = Depends(get_current_patient),
    db: AsyncSession = Depends(get_db),
):
    patient_id = payload["patient_id"]
    intervention = payload["intervention"]
    treatment_value = int(payload["treatment_value"])

    latest = (
        await db.execute(
            select(RiskRecord).where(RiskRecord.patient_id == patient_id).order_by(RiskRecord.predicted_at.desc())
        )
    ).scalars().first()
    patient_risk = float(latest.risk_score_calibrated) if latest else 0.5
    return success_response(counterfactual_effect(patient_risk, intervention, treatment_value))
