from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ChatMessageRequest(BaseModel):
    patient_id: str
    message: str = Field(min_length=1, max_length=4000)
    context: str = "general"


class ChatMessageResponse(BaseModel):
    reply: str
    sources: list[str]
    suggested_actions: list[str]


class ChatHistoryItem(BaseModel):
    role: str
    message: str
    timestamp: datetime
