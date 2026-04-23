from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.alert import Alert, AlertSeverity
from app.models.digital_twin import DigitalTwin


def _load_thresholds() -> dict:
    p = Path(__file__).resolve().parents[3] / "ml" / "modules" / "12_early_warning" / "alert_thresholds.json"
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


async def check_patient_alerts(db: AsyncSession, patient_id: str) -> list[Alert]:
    twin = (
        await db.execute(select(DigitalTwin).where(DigitalTwin.patient_id == patient_id))
    ).scalar_one_or_none()
    if twin is None:
        return []

    state = twin.twin_state or {}
    thresholds = _load_thresholds()

    suggestions = {
        "sysBP": "Seek blood pressure evaluation.",
        "totChol": "Consult dietitian for cholesterol management.",
        "BMI": "Target 5-10% weight reduction.",
        "heartRate": "Review exercise and cardiovascular monitoring.",
        "glucose": "Monitor fasting blood sugar.",
    }

    m = {
        "sysBP": float(state.get("trestbps", 120)),
        "totChol": float(state.get("chol", 200)),
        "BMI": float(state.get("bmi", 27) or 27),
        "heartRate": float(max(45.0, 210 - float(state.get("thalach", 150)))),
        "glucose": 130.0 if int(state.get("fbs", 0)) == 1 else 90.0,
    }

    created: list[Alert] = []
    for feature, value in m.items():
        if feature not in thresholds:
            continue
        t = thresholds[feature]
        std = max(float(t.get("std", 1.0)), 1e-6)
        z = float((value - float(t.get("mean", 0.0))) / std)

        severity = None
        if abs(z) > 3:
            severity = AlertSeverity.high
        elif abs(z) > 2:
            severity = AlertSeverity.medium

        if severity is None:
            continue

        alert = Alert(
            patient_id=patient_id,
            triggered_at=datetime.now(timezone.utc),
            feature=feature,
            current_value=value,
            z_score=z,
            severity=severity,
            suggestion=suggestions.get(feature, "Please review this metric with your doctor."),
        )
        db.add(alert)
        created.append(alert)

    if created:
        await db.commit()
        for a in created:
            await db.refresh(a)

    return created
