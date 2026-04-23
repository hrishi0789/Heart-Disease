from __future__ import annotations

from pydantic import BaseModel


class ExplainRequest(BaseModel):
    patient_id: str
    record_id: str


class ShapExplainResponse(BaseModel):
    shap_values: dict[str, float]
    expected_value: float
    force_plot_data: dict
    waterfall_data: dict
    summary: str


class LimeFeature(BaseModel):
    feature: str
    weight: float
    value: float


class LimeExplainResponse(BaseModel):
    lime_features: list[LimeFeature]
    intercept: float
    prediction_local: float


class GlobalExplainItem(BaseModel):
    feature: str
    mean_abs_shap: float
    rank: int


class GlobalExplainResponse(BaseModel):
    global_shap: list[GlobalExplainItem]
    feature_descriptions: dict[str, str]
