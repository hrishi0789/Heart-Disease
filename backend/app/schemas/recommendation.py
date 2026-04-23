from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class RecommendationRequest(BaseModel):
    patient_id: str


class RecommendationItem(BaseModel):
    id: str
    category: str
    title: str
    description: str
    priority: str
    estimated_risk_reduction: float
    source: str
    similar_patients_improved: int


class InterventionStep(BaseModel):
    step: int
    action: str
    expected_risk_after: float


class RecommendationResponse(BaseModel):
    recommendations: list[RecommendationItem]
    intervention_plan: list[InterventionStep]


class RecommendationHistoryItem(BaseModel):
    generated_at: datetime
    patient_id: str
    recommendations: list[RecommendationItem]
