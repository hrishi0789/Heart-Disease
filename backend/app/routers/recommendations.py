from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_patient
from app.models.user import User
from app.services.recommendation_service import generate_recommendations
from app.utils.response import success_response

router = APIRouter(prefix="/recommend", tags=["recommendations"])

RECOMMEND_HISTORY: dict[str, list[dict]] = {}


@router.post("/")
async def recommend(
    payload: dict,
    _: User = Depends(get_current_patient),
    db: AsyncSession = Depends(get_db),
):
    patient_id = payload.get("patient_id")
    result = await generate_recommendations(db, patient_id)
    RECOMMEND_HISTORY.setdefault(patient_id, []).append(
        {"generated_at": datetime.now(timezone.utc), "patient_id": patient_id, **result}
    )
    RECOMMEND_HISTORY[patient_id] = RECOMMEND_HISTORY[patient_id][-50:]
    return success_response(result)


@router.get("/history/{patient_id}")
async def recommendation_history(
    patient_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: User = Depends(get_current_patient),
):
    rows = RECOMMEND_HISTORY.get(patient_id, [])
    total = len(rows)
    start = (page - 1) * page_size
    items = rows[start : start + page_size]
    return success_response({"items": items, "total": total, "page": page, "page_size": page_size})
