from __future__ import annotations

from datetime import datetime, timezone

import numpy as np
import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.alert import Alert
from app.models.digital_twin import DigitalTwin
from app.models.patient_profile import PatientProfile
from app.models.risk_record import RiskRecord
from app.services.ml_service import get_model
from app.utils.feature_mapper import UCI_FEATURES


def _default_twin_state(profile: PatientProfile) -> dict:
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


async def update_twin(db: AsyncSession, patient_id: str, risk_record: RiskRecord) -> DigitalTwin:
    twin = (
        await db.execute(select(DigitalTwin).where(DigitalTwin.patient_id == patient_id))
    ).scalar_one_or_none()

    if twin is None:
        profile = (
            await db.execute(select(PatientProfile).where(PatientProfile.id == patient_id))
        ).scalar_one()
        twin = DigitalTwin(
            patient_id=patient_id,
            twin_state=_default_twin_state(profile),
            risk_history=[],
            simulation_horizon=0,
        )
        db.add(twin)

    history = list(twin.risk_history or [])
    history.append(
        {
            "timestamp": risk_record.predicted_at.isoformat(),
            "risk_score": float(risk_record.risk_score_calibrated),
            "risk_label": risk_record.risk_label.value if hasattr(risk_record.risk_label, "value") else str(risk_record.risk_label),
            "top_shap_features": [x.get("feature") for x in (risk_record.top_features or [])[:5]],
        }
    )
    twin.risk_history = history
    twin.last_updated = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(twin)
    return twin


async def get_trend(db: AsyncSession, patient_id: str) -> dict:
    twin = (
        await db.execute(select(DigitalTwin).where(DigitalTwin.patient_id == patient_id))
    ).scalar_one_or_none()
    if twin is None or not twin.risk_history:
        return {"trend_direction": "stable", "slope": 0.0, "last_5_scores": [], "alert_count": 0}

    scores = [float(x["risk_score"]) for x in twin.risk_history[-5:]]
    x = np.arange(len(scores))
    slope = float(np.polyfit(x, np.array(scores), 1)[0]) if len(scores) >= 2 else 0.0
    direction = "worsening" if slope > 0.01 else "improving" if slope < -0.01 else "stable"

    alert_count = (
        await db.execute(
            select(func.count(Alert.id)).where(Alert.patient_id == patient_id, Alert.is_acknowledged.is_(False))
        )
    ).scalar_one()

    return {
        "trend_direction": direction,
        "slope": slope,
        "last_5_scores": scores,
        "alert_count": int(alert_count),
    }


async def simulate_future(db: AsyncSession, patient_id: str, horizon: int) -> dict:
    twin = (
        await db.execute(select(DigitalTwin).where(DigitalTwin.patient_id == patient_id))
    ).scalar_one_or_none()
    if twin is None:
        raise ValueError("Twin not found")

    model = get_model("time_xgb_regressor")
    if model is None:
        return {
            "time_steps": list(range(1, horizon + 1)),
            "predicted_risks": [0.5] * horizon,
            "feature_trajectories": {},
            "trend": "stable",
        }

    # Build a small regressor-friendly frame with mapped aliases.
    state = dict(twin.twin_state)
    seq = []
    current = {
        "male": int(state.get("sex", 1)),
        "age": float(state.get("age", 50)),
        "education": 2.0,
        "currentSmoker": int(bool(state.get("smoking", False))),
        "cigsPerDay": 10.0 if state.get("smoking") else 0.0,
        "BPMeds": int(float(state.get("trestbps", 120)) > 140),
        "prevalentStroke": 0,
        "prevalentHyp": int(float(state.get("trestbps", 120)) > 140),
        "diabetes": int(state.get("fbs", 0)),
        "totChol": float(state.get("chol", 200)),
        "sysBP": float(state.get("trestbps", 120)),
        "diaBP": float(state.get("trestbps", 120)) * 0.65,
        "BMI": float(state.get("bmi", 27) or 27),
        "heartRate": max(50.0, 210 - float(state.get("thalach", 150))),
        "glucose": 130.0 if int(state.get("fbs", 0)) == 1 else 90.0,
        "TenYearCHD": 0,
    }

    for _ in range(horizon):
        df = pd.DataFrame([current])
        risk = float(model.predict(df)[0])
        seq.append(risk)

        current["totChol"] += 1.5
        current["sysBP"] += 0.6
        current["BMI"] += 0.1

    trend = "improving" if seq[-1] < seq[0] - 0.02 else "worsening" if seq[-1] > seq[0] + 0.02 else "stable"
    twin.simulation_horizon = horizon
    twin.last_updated = datetime.now(timezone.utc)
    await db.commit()

    return {
        "time_steps": list(range(1, horizon + 1)),
        "predicted_risks": [float(x) for x in seq],
        "feature_trajectories": {
            "totChol": [float(current["totChol"] - 1.5 * (horizon - i - 1)) for i in range(horizon)],
            "sysBP": [float(current["sysBP"] - 0.6 * (horizon - i - 1)) for i in range(horizon)],
            "BMI": [float(current["BMI"] - 0.1 * (horizon - i - 1)) for i in range(horizon)],
        },
        "trend": trend,
    }
