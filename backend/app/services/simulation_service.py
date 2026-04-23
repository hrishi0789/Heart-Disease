from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.patient_profile import PatientProfile
from app.models.scenario_log import ScenarioLog
from app.services.prediction_service import predict


@dataclass
class ScenarioRun:
    base_risk: float
    modified_risk: float
    risk_delta: float
    risk_delta_pct: float
    shap_delta: dict[str, float]
    interpretation: str


def _patient_to_dict(profile: PatientProfile) -> dict:
    return {
        "age": profile.age,
        "sex": profile.sex,
        "cp": profile.cp,
        "trestbps": profile.trestbps,
        "chol": profile.chol,
        "fbs": profile.fbs,
        "restecg": profile.restecg,
        "thalach": profile.thalach,
        "exang": profile.exang,
        "oldpeak": profile.oldpeak,
        "slope": profile.slope,
        "ca": profile.ca,
        "thal": profile.thal,
        "height_cm": profile.height_cm,
        "weight_kg": profile.weight_kg,
        "bmi": profile.bmi,
        "smoking": profile.smoking,
        "alcohol_intake": profile.alcohol_intake,
        "physical_activity": profile.physical_activity,
    }


async def run_scenario(
    db: AsyncSession, patient_id: str, modifications: dict[str, float]
) -> tuple[ScenarioRun, ScenarioLog]:
    patient = (
        await db.execute(select(PatientProfile).where(PatientProfile.id == patient_id))
    ).scalar_one()

    base_features = _patient_to_dict(patient)
    modified = dict(base_features)
    modified.update(modifications)

    base_pred = predict(base_features)
    mod_pred = predict(modified)

    shap_delta = {
        k: float(mod_pred.shap_values.get(k, 0.0) - base_pred.shap_values.get(k, 0.0))
        for k in base_pred.shap_values.keys()
    }

    delta = float(mod_pred.risk_score_calibrated - base_pred.risk_score_calibrated)
    delta_pct = float((delta / max(base_pred.risk_score_calibrated, 1e-6)) * 100.0)

    run = ScenarioRun(
        base_risk=float(base_pred.risk_score_calibrated),
        modified_risk=float(mod_pred.risk_score_calibrated),
        risk_delta=delta,
        risk_delta_pct=delta_pct,
        shap_delta=shap_delta,
        interpretation=(
            f"Scenario changes adjusted risk by {delta_pct:.2f}%. "
            f"Risk moved from {base_pred.risk_score_calibrated:.3f} to {mod_pred.risk_score_calibrated:.3f}."
        ),
    )

    log = ScenarioLog(
        patient_id=patient_id,
        base_risk=run.base_risk,
        modified_risk=run.modified_risk,
        risk_delta=run.risk_delta,
        modifications=modifications,
        shap_delta=run.shap_delta,
    )
    db.add(log)
    await db.commit()
    await db.refresh(log)
    return run, log


async def sensitivity_analysis(db: AsyncSession, patient_id: str, feature: str, steps: int = 20) -> dict:
    patient = (
        await db.execute(select(PatientProfile).where(PatientProfile.id == patient_id))
    ).scalar_one()
    base = _patient_to_dict(patient)

    bounds = get_feature_bounds()
    f_bounds = bounds.get(feature)
    if not f_bounds:
        raise ValueError(f"No bounds for feature: {feature}")

    values = np.linspace(f_bounds["min"], f_bounds["max"], steps)
    risks = []
    for v in values:
        mod = dict(base)
        mod[feature] = float(v)
        risks.append(float(predict(mod).risk_score_calibrated))

    best_idx = int(np.argmin(risks))
    return {
        "feature": feature,
        "values": [float(v) for v in values],
        "risk_scores": risks,
        "optimal_value": float(values[best_idx]),
        "current_value": float(base[feature]),
    }


def get_feature_bounds() -> dict:
    p = Path(__file__).resolve().parents[3] / "ml" / "modules" / "05_scenario_engine" / "feature_bounds.json"
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))
