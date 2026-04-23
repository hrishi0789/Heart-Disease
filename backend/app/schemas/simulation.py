from __future__ import annotations

from pydantic import BaseModel, Field


class ScenarioRequest(BaseModel):
    patient_id: str
    modifications: dict[str, float]
    explain: bool = True


class ScenarioResponse(BaseModel):
    base_risk: float
    modified_risk: float
    risk_delta: float
    risk_delta_pct: float
    shap_delta: dict[str, float]
    interpretation: str
    scenario_id: str


class SensitivityRequest(BaseModel):
    patient_id: str
    feature: str
    steps: int = Field(default=20, ge=5, le=100)


class SensitivityResponse(BaseModel):
    feature: str
    values: list[float]
    risk_scores: list[float]
    optimal_value: float
    current_value: float


class TimeSimulationRequest(BaseModel):
    patient_id: str
    horizon: int = Field(default=5, ge=1, le=10)


class TimeSimulationResponse(BaseModel):
    time_steps: list[int]
    predicted_risks: list[float]
    feature_trajectories: dict[str, list[float]]
    trend: str
