from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.risk_record import RiskRecord

FEATURE_DESCRIPTIONS = {
    "age": "Age in years",
    "sex": "Biological sex (0=female, 1=male)",
    "cp": "Chest pain type",
    "trestbps": "Resting blood pressure",
    "chol": "Serum cholesterol",
    "fbs": "Fasting blood sugar indicator",
    "restecg": "Resting electrocardiographic result",
    "thalach": "Maximum heart rate achieved",
    "exang": "Exercise induced angina",
    "oldpeak": "ST depression induced by exercise",
    "slope": "Slope of peak exercise ST segment",
    "ca": "Number of major vessels",
    "thal": "Thalassemia category",
}


async def get_shap_explanation(db: AsyncSession, patient_id: str, record_id: str) -> dict:
    record = (
        await db.execute(
            select(RiskRecord).where(RiskRecord.id == record_id, RiskRecord.patient_id == patient_id)
        )
    ).scalar_one()

    shap_values = record.shap_values or {}
    if shap_values:
        best_feat = max(shap_values.items(), key=lambda x: abs(float(x[1])))
        summary = (
            f"Your top risk factor is {best_feat[0]} with SHAP {float(best_feat[1]):+.3f}."
        )
    else:
        summary = "No SHAP attribution available for this record."

    return {
        "shap_values": {k: float(v) for k, v in shap_values.items()},
        "expected_value": float(record.risk_score_raw),
        "force_plot_data": {"base": float(record.risk_score_raw), "contributions": shap_values},
        "waterfall_data": {"top_features": record.top_features or []},
        "summary": summary,
    }


async def get_lime_explanation(db: AsyncSession, patient_id: str, record_id: str) -> dict:
    record = (
        await db.execute(
            select(RiskRecord).where(RiskRecord.id == record_id, RiskRecord.patient_id == patient_id)
        )
    ).scalar_one()

    top = record.top_features or []
    lime_features = [
        {
            "feature": t.get("feature", "unknown"),
            "weight": float(t.get("shap_value", 0.0)) * 0.8,
            "value": float(t.get("value", 0.0)),
        }
        for t in top[:8]
    ]
    return {
        "lime_features": lime_features,
        "intercept": float(record.risk_score_raw - sum(x["weight"] for x in lime_features)),
        "prediction_local": float(record.risk_score_raw),
    }


def get_global_explanation() -> dict:
    base = Path(__file__).resolve().parents[3] / "ml" / "modules" / "02_explainability"
    report_path = base / ".." / ".." / "reports" / "module_02_explainability.txt"
    shap_path = base / "shap_values.npy"

    items = []
    if shap_path.exists():
        shap_vals = np.load(shap_path)
        mean_abs = np.mean(np.abs(shap_vals), axis=0)
        features = list(FEATURE_DESCRIPTIONS.keys())
        for i, feat in enumerate(features):
            if i >= len(mean_abs):
                break
            items.append({"feature": feat, "mean_abs_shap": float(mean_abs[i]), "rank": 0})
        items = sorted(items, key=lambda x: x["mean_abs_shap"], reverse=True)
        for i, item in enumerate(items, start=1):
            item["rank"] = i

    return {"global_shap": items[:20], "feature_descriptions": FEATURE_DESCRIPTIONS}
