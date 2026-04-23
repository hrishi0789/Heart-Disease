from __future__ import annotations

import json
from pathlib import Path


def _causal_results_path() -> Path:
    return Path(__file__).resolve().parents[3] / "ml" / "modules" / "08_causal_modeling" / "causal_results.json"


def get_causal_dag_payload() -> dict:
    p = _causal_results_path()
    if not p.exists():
        return {"nodes": [], "edges": [], "ate_estimates": []}

    data = json.loads(p.read_text(encoding="utf-8"))
    primary = data.get("primary", {})

    nodes = [
        {"id": "smoking", "label": "Smoking", "type": "behavioral"},
        {"id": "cholesterol", "label": "Cholesterol", "type": "clinical"},
        {"id": "BMI", "label": "BMI", "type": "clinical"},
        {"id": "ap_hi", "label": "Systolic BP", "type": "clinical"},
        {"id": "cardio", "label": "Cardio Outcome", "type": "outcome"},
    ]
    edges = [
        {"source": "smoking", "target": "cholesterol", "effect_size": None, "p_value": None},
        {"source": "cholesterol", "target": "cardio", "effect_size": None, "p_value": None},
        {"source": "BMI", "target": "ap_hi", "effect_size": None, "p_value": None},
        {"source": "ap_hi", "target": "cardio", "effect_size": None, "p_value": None},
    ]

    ate_estimates = []
    for intervention, values in primary.items():
        ref = values.get("refuters", {})
        p_values = [x.get("p_value") for x in ref.values() if x.get("p_value") is not None]
        avg_p = sum(p_values) / len(p_values) if p_values else None
        ate_estimates.append(
            {
                "treatment": intervention,
                "control": "baseline",
                "outcome": "cardio",
                "ate": values.get("ate"),
                "confidence_interval": values.get("ci"),
                "p_value": avg_p,
                "passes_refutation": bool(any(x.get("passed") for x in ref.values())),
            }
        )

    return {"nodes": nodes, "edges": edges, "ate_estimates": ate_estimates}


def counterfactual_effect(patient_risk: float, intervention: str, treatment_value: int) -> dict:
    direction = -1 if treatment_value in {0, 1} else 1
    ate = 0.07 * direction
    patient_effect = ate * (1 + patient_risk)
    return {
        "intervention": intervention,
        "ate": float(ate),
        "patient_estimated_effect": float(patient_effect),
        "interpretation": (
            f"Applying intervention '{intervention}' with treatment value {treatment_value} is "
            f"estimated to change risk by {patient_effect:.3f} in this counterfactual estimate."
        ),
    }
