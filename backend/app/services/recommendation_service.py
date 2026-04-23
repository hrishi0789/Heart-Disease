from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.patient_profile import PatientProfile
from app.services.prediction_service import predict
from app.services.rl_service import generate_intervention_plan


def _rule_recommendations(profile: PatientProfile) -> list[dict]:
    recs = []
    if profile.chol > 240:
        recs.append(
            {
                "id": "rule_chol",
                "category": "dietary",
                "title": "Manage Cholesterol",
                "description": "Consult dietitian for cholesterol management.",
                "priority": "high",
                "estimated_risk_reduction": 0.12,
                "source": "rule_based",
                "similar_patients_improved": 180,
            }
        )
    if profile.trestbps > 140:
        recs.append(
            {
                "id": "rule_bp",
                "category": "medical",
                "title": "Blood Pressure Follow-Up",
                "description": "Seek BP evaluation and medication review.",
                "priority": "urgent",
                "estimated_risk_reduction": 0.14,
                "source": "rule_based",
                "similar_patients_improved": 220,
            }
        )
    if (profile.bmi or 0) > 30:
        recs.append(
            {
                "id": "rule_bmi",
                "category": "lifestyle",
                "title": "Weight Reduction Goal",
                "description": "Target 5-10% weight reduction.",
                "priority": "high",
                "estimated_risk_reduction": 0.10,
                "source": "rule_based",
                "similar_patients_improved": 160,
            }
        )
    if profile.fbs == 1:
        recs.append(
            {
                "id": "rule_fbs",
                "category": "monitoring",
                "title": "Glucose Monitoring",
                "description": "Monitor fasting glucose and HbA1c.",
                "priority": "medium",
                "estimated_risk_reduction": 0.07,
                "source": "rule_based",
                "similar_patients_improved": 140,
            }
        )

    if not recs:
        recs.append(
            {
                "id": "general_prevention",
                "category": "lifestyle",
                "title": "Maintain Preventive Lifestyle",
                "description": "Continue regular activity, healthy diet, and periodic screening.",
                "priority": "low",
                "estimated_risk_reduction": 0.03,
                "source": "rule_based",
                "similar_patients_improved": 95,
            }
        )
    return recs


async def generate_recommendations(db: AsyncSession, patient_id: str) -> dict:
    profile = (
        await db.execute(select(PatientProfile).where(PatientProfile.id == patient_id))
    ).scalar_one()

    feats = {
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
    }

    pred = predict(feats)
    recs = sorted(_rule_recommendations(profile), key=lambda x: x["estimated_risk_reduction"], reverse=True)
    plan = generate_intervention_plan(pred.risk_score_calibrated)
    return {"recommendations": recs, "intervention_plan": plan}
