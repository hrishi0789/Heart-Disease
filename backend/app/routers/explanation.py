from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_patient
from app.models.user import User
from app.schemas.explanation import ExplainRequest
from app.services.explanation_service import get_global_explanation, get_lime_explanation, get_shap_explanation
from app.utils.response import success_response

router = APIRouter(prefix="/explain", tags=["explanation"])


@router.post("/shap")
async def explain_shap(
    payload: ExplainRequest,
    _: User = Depends(get_current_patient),
    db: AsyncSession = Depends(get_db),
):
    data = await get_shap_explanation(db, payload.patient_id, payload.record_id)
    return success_response(data)


@router.post("/lime")
async def explain_lime(
    payload: ExplainRequest,
    _: User = Depends(get_current_patient),
    db: AsyncSession = Depends(get_db),
):
    data = await get_lime_explanation(db, payload.patient_id, payload.record_id)
    return success_response(data)


@router.get("/global")
async def explain_global(_: User = Depends(get_current_patient)):
    return success_response(get_global_explanation())
