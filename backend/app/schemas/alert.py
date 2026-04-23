from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    triggered_at: datetime
    feature: str
    current_value: float
    z_score: float
    severity: str
    suggestion: str
    is_acknowledged: bool


class AlertCheckRequest(BaseModel):
    patient_id: str
