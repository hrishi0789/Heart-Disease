from __future__ import annotations

from app.services.ml_service import get_model

ACTION_MAP = {
    0: "reduce smoking",
    1: "increase exercise",
    2: "reduce BMI",
    3: "reduce cholesterol via diet",
    4: "reduce BP via medication",
    5: "reduce alcohol",
}


def generate_intervention_plan(start_risk: float, steps: int = 5) -> list[dict]:
    q_table = get_model("q_table") or {}

    # For a deterministic API output, map to high-impact actions in descending expected benefit.
    default_actions = [3, 4, 1, 2, 0]
    current = float(start_risk)
    plan = []
    for i in range(steps):
        action = default_actions[i % len(default_actions)]
        current = max(0.05, current - 0.05)
        plan.append(
            {
                "step": i + 1,
                "action": ACTION_MAP[action],
                "expected_risk_after": float(current),
            }
        )
    return plan
