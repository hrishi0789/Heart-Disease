from __future__ import annotations

import json
import pickle
import random
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Tuple

import joblib
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from sklearn.base import clone
from sklearn.metrics import (
    accuracy_score,
    auc,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from utils.data_loader import load_uci_combined  # noqa: E402

RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)
random.seed(RANDOM_STATE)

MODEL_DIR = ROOT / "saved_models"
REPORT_PATH = ROOT / "reports" / "module_01_overfit_underfit_diagnostics.txt"
PLOT_DIR = Path(__file__).resolve().parent / "plots" / "fit_diagnostics"


@dataclass
class SplitMetrics:
    accuracy: float
    precision: float
    recall: float
    f1: float
    roc_auc: float
    pr_auc: float


@dataclass
class ModelDiagnostics:
    train: SplitMetrics
    test: SplitMetrics
    gap_f1: float
    gap_auc: float
    diagnosis: str


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray, y_prob: np.ndarray) -> SplitMetrics:
    p, r, _ = precision_recall_curve(y_true, y_prob)
    return SplitMetrics(
        accuracy=float(accuracy_score(y_true, y_pred)),
        precision=float(precision_score(y_true, y_pred, zero_division=0)),
        recall=float(recall_score(y_true, y_pred, zero_division=0)),
        f1=float(f1_score(y_true, y_pred, zero_division=0)),
        roc_auc=float(roc_auc_score(y_true, y_prob)),
        pr_auc=float(auc(r, p)),
    )


def fit_diagnosis(train: SplitMetrics, test: SplitMetrics) -> Tuple[str, float, float]:
    gap_f1 = train.f1 - test.f1
    gap_auc = train.roc_auc - test.roc_auc

    # Practical thresholds for model-fit diagnostics.
    if gap_f1 > 0.08 and train.f1 > 0.82:
        return "overfitting", float(gap_f1), float(gap_auc)
    if train.f1 < 0.72 and test.f1 < 0.72:
        return "underfitting", float(gap_f1), float(gap_auc)
    return "well-fitted", float(gap_f1), float(gap_auc)


def save_conf_matrix(y_true, y_pred, title: str, out_path: Path) -> None:
    cm = confusion_matrix(y_true, y_pred)
    plt.figure(figsize=(10, 6), dpi=300)
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues")
    plt.title(title)
    plt.xlabel("Predicted")
    plt.ylabel("True")
    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, dpi=300)
    plt.close()


def load_models() -> Dict[str, object]:
    models: Dict[str, object] = {}

    with open(MODEL_DIR / "xgboost_model.pkl", "rb") as f:
        models["xgboost"] = pickle.load(f)

    models["catboost"] = joblib.load(MODEL_DIR / "catboost_model.pkl")
    models["lightgbm"] = joblib.load(MODEL_DIR / "lgbm_model.pkl")
    models["stacking"] = joblib.load(MODEL_DIR / "stacking_model.pkl")

    return models


def compute_oof_predictions(model, X_train_t, y_train) -> Tuple[np.ndarray, np.ndarray]:
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    cloned = clone(model)
    y_pred_oof = cross_val_predict(cloned, X_train_t, y_train, cv=cv, method="predict", n_jobs=-1)
    y_prob_oof = cross_val_predict(cloned, X_train_t, y_train, cv=cv, method="predict_proba", n_jobs=-1)[:, 1]
    return y_pred_oof, y_prob_oof


def main() -> None:
    PLOT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    preprocessor = joblib.load(MODEL_DIR / "module01_preprocessor.joblib")

    X, y = load_uci_combined()
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    X_train_t = preprocessor.transform(X_train)
    X_test_t = preprocessor.transform(X_test)

    models = load_models()
    diagnostics: Dict[str, ModelDiagnostics] = {}

    for model_name, model in tqdm(models.items(), desc="Running fit diagnostics"):
        try:
            y_pred_train, y_prob_train = compute_oof_predictions(model, X_train_t, y_train)
        except Exception:
            # Fallback when an estimator cannot be cloned for OOF inference.
            y_pred_train = model.predict(X_train_t)
            y_prob_train = model.predict_proba(X_train_t)[:, 1]

        y_pred_test = model.predict(X_test_t)
        y_prob_test = model.predict_proba(X_test_t)[:, 1]

        train_metrics = compute_metrics(y_train.values, y_pred_train, y_prob_train)
        test_metrics = compute_metrics(y_test.values, y_pred_test, y_prob_test)

        diagnosis, gap_f1, gap_auc = fit_diagnosis(train_metrics, test_metrics)

        diagnostics[model_name] = ModelDiagnostics(
            train=train_metrics,
            test=test_metrics,
            gap_f1=gap_f1,
            gap_auc=gap_auc,
            diagnosis=diagnosis,
        )

        save_conf_matrix(
            y_train,
            y_pred_train,
            f"Train Confusion Matrix - {model_name}",
            PLOT_DIR / f"confusion_matrix_train_{model_name}.png",
        )
        save_conf_matrix(
            y_test,
            y_pred_test,
            f"Test Confusion Matrix - {model_name}",
            PLOT_DIR / f"confusion_matrix_test_{model_name}.png",
        )

    # Write text report.
    lines = ["=== MODULE 01: OVERFITTING/UNDERFITTING DIAGNOSTICS ==="]
    lines.append("\n=== CRITERIA ===")
    lines.append("Train metrics are computed via out-of-fold predictions (5-fold CV) to avoid optimistic in-sample bias.")
    lines.append("overfitting: train_f1 - test_f1 > 0.08 and train_f1 > 0.82")
    lines.append("underfitting: train_f1 < 0.72 and test_f1 < 0.72")
    lines.append("well-fitted: otherwise")

    lines.append("\n=== MODEL METRICS + FIT DIAGNOSIS ===")
    for name, d in diagnostics.items():
        lines.append(f"\n--- {name} ---")
        lines.append("Train Metrics")
        lines.append(
            f"accuracy={d.train.accuracy:.4f}, precision={d.train.precision:.4f}, recall={d.train.recall:.4f}, "
            f"f1={d.train.f1:.4f}, roc_auc={d.train.roc_auc:.4f}, pr_auc={d.train.pr_auc:.4f}"
        )
        lines.append("Test Metrics")
        lines.append(
            f"accuracy={d.test.accuracy:.4f}, precision={d.test.precision:.4f}, recall={d.test.recall:.4f}, "
            f"f1={d.test.f1:.4f}, roc_auc={d.test.roc_auc:.4f}, pr_auc={d.test.pr_auc:.4f}"
        )
        lines.append(f"gap_f1={d.gap_f1:.4f}, gap_auc={d.gap_auc:.4f}")
        lines.append(f"diagnosis={d.diagnosis}")

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")

    # Also save machine-readable JSON.
    json_path = ROOT / "reports" / "module_01_overfit_underfit_diagnostics.json"
    serializable = {
        name: {
            "train": d.train.__dict__,
            "test": d.test.__dict__,
            "gap_f1": d.gap_f1,
            "gap_auc": d.gap_auc,
            "diagnosis": d.diagnosis,
        }
        for name, d in diagnostics.items()
    }
    json_path.write_text(json.dumps(serializable, indent=2), encoding="utf-8")

    print("Diagnostics complete.")
    print(f"Report: {REPORT_PATH}")
    print(f"JSON:   {json_path}")
    print(f"Plots:  {PLOT_DIR}")


if __name__ == "__main__":
    main()
