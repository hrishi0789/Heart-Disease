from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class RiskSnapshotSchema(BaseModel):
    timestamp: datetime
    risk_score: float
    risk_label: str
    top_shap_features: list[str]


class TwinResponse(BaseModel):
    id: str
    patient_id: str
    twin_state: dict
    risk_history: list[dict]
    last_updated: datetime
    simulation_horizon: int


class TwinUpdateRequest(BaseModel):
    updates: dict


class TwinTrendResponse(BaseModel):
    trend_direction: str
    slope: float
    last_5_scores: list[float]
    alert_count: int
