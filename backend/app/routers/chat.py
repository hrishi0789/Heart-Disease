from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_patient
from app.models.user import User
from app.schemas.chat import ChatMessageRequest
from app.services.chat_service import get_chat_history, handle_chat_message
from app.utils.response import success_response

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/message")
async def chat_message(
    payload: ChatMessageRequest,
    _: User = Depends(get_current_patient),
    db: AsyncSession = Depends(get_db),
):
    data = await handle_chat_message(db, payload.patient_id, payload.message, payload.context)
    return success_response(data)


@router.get("/history/{patient_id}")
async def chat_history(patient_id: str, _: User = Depends(get_current_patient)):
    return success_response(get_chat_history(patient_id, limit=20))
