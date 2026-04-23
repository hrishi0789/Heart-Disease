from __future__ import annotations

from fastapi import APIRouter, Depends

from app.dependencies import get_current_doctor
from app.models.user import User
from app.services.fairness_service import get_fairness_report
from app.utils.response import success_response

router = APIRouter(prefix="/fairness", tags=["fairness"])


@router.get("/report")
async def fairness_report(_: User = Depends(get_current_doctor)):
    return success_response(get_fairness_report())
