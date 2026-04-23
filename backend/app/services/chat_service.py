from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.patient_profile import PatientProfile
from app.models.risk_record import RiskRecord
from app.services.recommendation_service import generate_recommendations
from app.services.twin_service import get_trend

CHAT_MEMORY: dict[str, list[dict[str, Any]]] = {}


async def build_context(patient_id: str, db: AsyncSession) -> str:
    profile = (
        await db.execute(select(PatientProfile).where(PatientProfile.id == patient_id))
    ).scalar_one_or_none()
    latest_record = (
        await db.execute(
            select(RiskRecord).where(RiskRecord.patient_id == patient_id).order_by(RiskRecord.predicted_at.desc())
        )
    ).scalars().first()

    trend = await get_trend(db, patient_id)
    recs = await generate_recommendations(db, patient_id) if profile else {"recommendations": []}

    context_lines = [
        "You are a cardiovascular assistant. Use only provided facts and avoid diagnosis claims.",
        f"Patient ID: {patient_id}",
        f"Trend: {trend}",
        f"Top recommendations: {recs.get('recommendations', [])[:3]}",
    ]

    if profile:
        context_lines.append(
            f"Profile summary: age={profile.age}, sex={profile.sex}, chol={profile.chol}, bp={profile.trestbps}, bmi={profile.bmi}"
        )

    if latest_record:
        context_lines.append(
            f"Latest risk: raw={latest_record.risk_score_raw:.3f}, calibrated={latest_record.risk_score_calibrated:.3f}, label={latest_record.risk_label}"
        )
        context_lines.append(f"Latest top features: {latest_record.top_features}")

    return "\n".join(context_lines)


async def query_ollama(system_prompt: str, user_message: str) -> str:
    settings = get_settings()
    payload = {
        "model": settings.OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        "stream": False,
    }
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post(f"{settings.OLLAMA_BASE_URL}/api/chat", json=payload)
        r.raise_for_status()
        data = r.json()
        return data.get("message", {}).get("content", "No response")


def fallback_response(patient_features: dict, shap_values: dict) -> str:
    if shap_values:
        top = max(shap_values.items(), key=lambda x: abs(float(x[1])))
        return (
            f"I could not reach the local LLM. Based on your latest record, {top[0]} appears to be "
            f"the strongest risk driver. Consider discussing targeted reduction strategies with your clinician."
        )
    return "I could not reach the local LLM. Please try again shortly."


async def handle_chat_message(db: AsyncSession, patient_id: str, message: str, context: str = "general") -> dict:
    prompt = await build_context(patient_id, db)

    try:
        reply = await query_ollama(prompt, message)
        sources = ["ollama", "risk_record", "recommendations", "patient_profile"]
    except Exception:
        latest = (
            await db.execute(
                select(RiskRecord).where(RiskRecord.patient_id == patient_id).order_by(RiskRecord.predicted_at.desc())
            )
        ).scalars().first()
        reply = fallback_response({}, latest.shap_values if latest else {})
        sources = ["fallback_rule_based", "risk_record"]

    suggested_actions = [
        "Ask how to lower your top SHAP risk factor",
        "Review recommended intervention plan",
        "Request a what-if simulation",
    ]

    CHAT_MEMORY.setdefault(patient_id, []).append(
        {"role": "user", "message": message, "timestamp": datetime.now(timezone.utc)}
    )
    CHAT_MEMORY.setdefault(patient_id, []).append(
        {"role": "assistant", "message": reply, "timestamp": datetime.now(timezone.utc)}
    )
    CHAT_MEMORY[patient_id] = CHAT_MEMORY[patient_id][-40:]

    return {"reply": reply, "sources": sources, "suggested_actions": suggested_actions}


def get_chat_history(patient_id: str, limit: int = 20) -> list[dict]:
    return CHAT_MEMORY.get(patient_id, [])[-limit:]
