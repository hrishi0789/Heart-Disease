from __future__ import annotations

from typing import Any

UCI_FEATURES = [
    "age",
    "sex",
    "cp",
    "trestbps",
    "chol",
    "fbs",
    "restecg",
    "thalach",
    "exang",
    "oldpeak",
    "slope",
    "ca",
    "thal",
]


def ensure_uci_feature_order(payload: dict[str, Any]) -> dict[str, float]:
    missing = [f for f in UCI_FEATURES if f not in payload]
    if missing:
        raise ValueError(f"Missing required features: {missing}")
    return {f: float(payload[f]) for f in UCI_FEATURES}


def add_lifestyle_defaults(payload: dict[str, Any]) -> dict[str, Any]:
    out = dict(payload)
    out.setdefault("height_cm", None)
    out.setdefault("weight_kg", None)
    out.setdefault("bmi", None)
    out.setdefault("smoking", None)
    out.setdefault("alcohol_intake", None)
    out.setdefault("physical_activity", None)
    return out
