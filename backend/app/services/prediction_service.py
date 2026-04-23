from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import shap

from app.services.calibration_service import calibrate_probability
from app.services.ml_service import get_model
from app.utils.feature_mapper import UCI_FEATURES, ensure_uci_feature_order


@dataclass
class PredictionResult:
    risk_score_raw: float
    risk_score_calibrated: float
    risk_label: str
    model_scores: dict[str, float]
    shap_values: dict[str, float]
    top_features: list[dict]


def _risk_label(score: float) -> str:
    if score < 0.3:
        return "low"
    if score <= 0.6:
        return "moderate"
    return "high"


def predict(features: dict) -> PredictionResult:
    ordered = ensure_uci_feature_order(features)
    frame = pd.DataFrame([ordered], columns=UCI_FEATURES)

    preprocessor = get_model("module01_preprocessor")
    if preprocessor is not None:
        arr = preprocessor.transform(frame)
        frame_infer = arr
    else:
        frame_infer = frame.values

    model_scores: dict[str, float] = {}
    successful_scores: dict[str, float] = {}

    for name, key in [
        ("xgboost", "xgboost"),
        ("catboost", "catboost"),
        ("lgbm", "lgbm"),
    ]:
        model = get_model(key)
        if model is None:
            model_scores[name] = 0.5
            continue
        try:
            prob = model.predict_proba(frame_infer)[:, 1][0]
            model_scores[name] = float(prob)
            successful_scores[name] = float(prob)
        except Exception:
            model_scores[name] = 0.5

    stacking = get_model("stacking")
    stacking_score: float | None = None
    if stacking is not None:
        try:
            stacking_score = float(stacking.predict_proba(frame_infer)[:, 1][0])
        except Exception:
            # Some stacking artifacts are trained on base-model probabilities instead of raw features.
            base_order = ["xgboost", "catboost", "lgbm"]
            if all(name in successful_scores for name in base_order):
                try:
                    meta_features = np.array(
                        [[successful_scores[name] for name in base_order]],
                        dtype=float,
                    )
                    stacking_score = float(stacking.predict_proba(meta_features)[:, 1][0])
                except Exception:
                    stacking_score = None

    if stacking_score is not None:
        model_scores["stacking"] = stacking_score
        successful_scores["stacking"] = stacking_score
    else:
        model_scores["stacking"] = 0.5

    if "stacking" in successful_scores:
        raw = successful_scores["stacking"]
    else:
        base_scores = [
            successful_scores[name]
            for name in ["xgboost", "catboost", "lgbm"]
            if name in successful_scores
        ]
        raw = float(np.mean(base_scores)) if base_scores else 0.5

    calibrated = calibrate_probability(raw, frame_infer)

    shap_values_dict: dict[str, float] = {f: 0.0 for f in UCI_FEATURES}
    xgb = get_model("xgboost")
    if xgb is not None:
        try:
            explainer = shap.TreeExplainer(xgb)
            shap_vals = explainer.shap_values(frame_infer)
            if isinstance(shap_vals, list):
                shap_arr = shap_vals[1][0]
            else:
                shap_arr = shap_vals[0]
            shap_values_dict = {f: float(v) for f, v in zip(UCI_FEATURES, shap_arr)}
        except Exception:
            pass

    ranked = sorted(shap_values_dict.items(), key=lambda x: abs(x[1]), reverse=True)[:5]
    top_features = [
        {
            "feature": feature,
            "value": float(ordered[feature]),
            "shap_value": float(value),
            "direction": "increase" if value >= 0 else "decrease",
        }
        for feature, value in ranked
    ]

    return PredictionResult(
        risk_score_raw=float(raw),
        risk_score_calibrated=float(calibrated),
        risk_label=_risk_label(calibrated),
        model_scores=model_scores,
        shap_values=shap_values_dict,
        top_features=top_features,
    )
