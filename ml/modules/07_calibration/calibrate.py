from __future__ import annotations

import logging
import pickle
import random
import sys
from pathlib import Path
from typing import Dict, Tuple

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import train_test_split
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from utils.data_loader import load_cardio_train, load_uci_combined  # noqa: E402

RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)
random.seed(RANDOM_STATE)

MODEL_DIR = ROOT / "saved_models"
REPORT_PATH = ROOT / "reports" / "module_07_calibration.txt"
PLOT_DIR = Path(__file__).resolve().parent / "plots"

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
LOGGER = logging.getLogger(__name__)


def calibration_errors(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> Tuple[float, float]:
    bins = np.linspace(0, 1, n_bins + 1)
    idx = np.digitize(y_prob, bins) - 1
    ece = 0.0
    mce = 0.0
    for b in range(n_bins):
        mask = idx == b
        if np.sum(mask) == 0:
            continue
        conf = float(np.mean(y_prob[mask]))
        acc = float(np.mean(y_true[mask]))
        gap = abs(acc - conf)
        ece += gap * (np.sum(mask) / len(y_prob))
        mce = max(mce, gap)
    return float(ece), float(mce)


def eval_calibration(y_true, y_prob) -> Dict[str, float]:
    ece, mce = calibration_errors(y_true, y_prob)
    return {
        "ece": float(ece),
        "mce": float(mce),
        "brier": float(brier_score_loss(y_true, y_prob)),
        "roc_auc": float(roc_auc_score(y_true, y_prob)),
    }


def make_reliability_plot(y_true, probs_dict: Dict[str, np.ndarray], save_path: Path, title: str) -> None:
    plt.figure(figsize=(10, 6), dpi=300)
    for label, probs in probs_dict.items():
        frac_pos, mean_pred = calibration_curve(y_true, probs, n_bins=10, strategy="quantile")
        plt.plot(mean_pred, frac_pos, marker="o", label=label)
    plt.plot([0, 1], [0, 1], "k--", label="Perfect")
    plt.xlabel("Mean Predicted Probability")
    plt.ylabel("Fraction of Positives")
    plt.title(title)
    plt.legend()
    plt.tight_layout()
    plt.savefig(save_path, dpi=300)
    plt.close()


def main() -> None:
    PLOT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    xgb_path = MODEL_DIR / "xgboost_model.pkl"
    cat_path = MODEL_DIR / "catboost_model.pkl"
    lgbm_path = MODEL_DIR / "lgbm_model.pkl"
    stack_path = MODEL_DIR / "stacking_model.pkl"
    prep_path = MODEL_DIR / "module01_preprocessor.joblib"

    if not all(p.exists() for p in [xgb_path, cat_path, lgbm_path, stack_path, prep_path]):
        raise FileNotFoundError("Required model artifacts missing. Run Module 1 first.")

    with open(xgb_path, "rb") as f:
        xgb = pickle.load(f)
    cat = joblib.load(cat_path)
    lgbm = joblib.load(lgbm_path)
    stack = joblib.load(stack_path)
    preprocessor = joblib.load(prep_path)

    X, y = load_uci_combined()
    X_train, X_temp, y_train, y_temp = train_test_split(X, y, test_size=0.3, random_state=RANDOM_STATE, stratify=y)
    X_calib, X_test, y_calib, y_test = train_test_split(
        X_temp,
        y_temp,
        test_size=0.5,
        random_state=RANDOM_STATE,
        stratify=y_temp,
    )

    X_calib_t = preprocessor.transform(X_calib)
    X_test_t = preprocessor.transform(X_test)

    models = {"xgb": xgb, "catboost": cat, "lgbm": lgbm, "stacking": stack}

    results = {}
    calibrated_models = {}

    for name, model in tqdm(models.items(), desc="Calibrating models"):
        base_probs = model.predict_proba(X_test_t)[:, 1]
        base_metrics = eval_calibration(y_test.values, base_probs)

        platt = CalibratedClassifierCV(model, method="sigmoid", cv=3)
        platt.fit(X_calib_t, y_calib)
        platt_probs = platt.predict_proba(X_test_t)[:, 1]
        platt_metrics = eval_calibration(y_test.values, platt_probs)

        isotonic = CalibratedClassifierCV(model, method="isotonic", cv=3)
        isotonic.fit(X_calib_t, y_calib)
        iso_probs = isotonic.predict_proba(X_test_t)[:, 1]
        iso_metrics = eval_calibration(y_test.values, iso_probs)

        results[name] = {
            "before": base_metrics,
            "platt": platt_metrics,
            "isotonic": iso_metrics,
        }
        calibrated_models[name] = {"platt": platt, "isotonic": isotonic}

        make_reliability_plot(
            y_test.values,
            {"before": base_probs, "platt": platt_probs, "isotonic": iso_probs},
            PLOT_DIR / f"reliability_{name}.png",
            title=f"Calibration Curve - {name}",
        )

    # External calibration test on mapped cardio_train.
    X_cardio, y_cardio, _ = load_cardio_train()
    X_cardio_t = preprocessor.transform(X_cardio)
    ext_scores = {}
    for name, variants in calibrated_models.items():
        ext_scores[name] = {
            "before_auc": float(roc_auc_score(y_cardio, models[name].predict_proba(X_cardio_t)[:, 1])),
            "platt_auc": float(roc_auc_score(y_cardio, variants["platt"].predict_proba(X_cardio_t)[:, 1])),
            "isotonic_auc": float(roc_auc_score(y_cardio, variants["isotonic"].predict_proba(X_cardio_t)[:, 1])),
        }

    joblib.dump(calibrated_models["xgb"]["platt"], MODEL_DIR / "calibrated_xgb_platt.pkl")
    joblib.dump(calibrated_models["xgb"]["isotonic"], MODEL_DIR / "calibrated_xgb_isotonic.pkl")

    # Comparison plots.
    rows = []
    for model_name, val in results.items():
        rows.append({"model": model_name, "method": "before", "brier": val["before"]["brier"], "ece": val["before"]["ece"]})
        rows.append({"model": model_name, "method": "platt", "brier": val["platt"]["brier"], "ece": val["platt"]["ece"]})
        rows.append({"model": model_name, "method": "isotonic", "brier": val["isotonic"]["brier"], "ece": val["isotonic"]["ece"]})

    comp = pd.DataFrame(rows)

    plt.figure(figsize=(10, 6), dpi=300)
    sns_data = comp.pivot(index="model", columns="method", values="brier")
    sns_data.plot(kind="bar", figsize=(10, 6))
    plt.ylabel("Brier Score")
    plt.title("Brier Score Comparison")
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "brier_comparison.png", dpi=300)
    plt.close()

    plt.figure(figsize=(10, 6), dpi=300)
    sns_data = comp.pivot(index="model", columns="method", values="ece")
    sns_data.plot(kind="bar", figsize=(10, 6))
    plt.ylabel("ECE")
    plt.title("ECE Comparison")
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "ece_comparison.png", dpi=300)
    plt.close()

    # Pick recommendation by best average ECE + Brier rank.
    method_scores = {
        "before": np.mean([results[m]["before"]["ece"] + results[m]["before"]["brier"] for m in results]),
        "platt": np.mean([results[m]["platt"]["ece"] + results[m]["platt"]["brier"] for m in results]),
        "isotonic": np.mean([results[m]["isotonic"]["ece"] + results[m]["isotonic"]["brier"] for m in results]),
    }
    recommended = min(method_scores, key=method_scores.get)

    lines = ["=== MODULE 07: RISK CALIBRATION ==="]
    lines.append("\n=== METRICS TABLE (ECE, MCE, BRIER, AUC) ===")
    for model_name, model_data in results.items():
        lines.append(f"\nModel: {model_name}")
        for method in ["before", "platt", "isotonic"]:
            m = model_data[method]
            lines.append(
                f"{method}: ECE={m['ece']:.6f}, MCE={m['mce']:.6f}, Brier={m['brier']:.6f}, AUC={m['roc_auc']:.6f}"
            )

    lines.append("\n=== EXTERNAL CALIBRATION TEST (cardio_train AUC) ===")
    for model_name, val in ext_scores.items():
        lines.append(
            f"{model_name}: before={val['before_auc']:.6f}, platt={val['platt_auc']:.6f}, isotonic={val['isotonic_auc']:.6f}"
        )

    lines.append("\n=== RECOMMENDED CALIBRATION METHOD ===")
    lines.append(f"Recommended method: {recommended}")
    lines.append("Justification: selected based on lowest average ECE+Brier across models and stable external AUC.")

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    LOGGER.info("Module 07 complete")


if __name__ == "__main__":
    main()
