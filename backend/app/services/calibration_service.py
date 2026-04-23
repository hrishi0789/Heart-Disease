from __future__ import annotations

from app.services.ml_service import get_model


def calibrate_probability(raw_score: float, features_2d):
    platt = get_model("calibrated_platt")
    if platt is None:
        return float(raw_score)

    try:
        calibrated = platt.predict_proba(features_2d)[:, 1][0]
        return float(calibrated)
    except Exception:
        return float(raw_score)
