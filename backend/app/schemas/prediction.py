from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.patient import PatientFeatures


class TopFeature(BaseModel):
    feature: str
    value: float
    shap_value: float
    direction: str


class RiskResponse(BaseModel):
    risk_score_raw: float
    risk_score_calibrated: float
    risk_label: str
    model_scores: dict[str, float]
    top_features: list[TopFeature]
    record_id: str


class BatchPredictRequest(BaseModel):
    items: list[PatientFeatures] = Field(default_factory=list, max_length=100)


class RiskRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    predicted_at: datetime
    risk_score_raw: float
    risk_score_calibrated: float
    risk_label: str
    model_used: str
    shap_values: dict
    top_features: list
    input_snapshot: dict


class PaginatedRiskRecordsResponse(BaseModel):
    items: list[RiskRecordResponse]
    total: int
    page: int
    page_size: int
