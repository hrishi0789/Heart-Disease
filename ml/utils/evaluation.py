from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Mapping

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from sklearn.metrics import (
    accuracy_score,
    auc,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)


def full_classification_report(model, X_test, y_test, model_name: str) -> Dict[str, float | str]:
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1] if hasattr(model, "predict_proba") else y_pred

    precision, recall, _ = precision_recall_curve(y_test, y_proba)
    pr_auc = auc(recall, precision)

    report = {
        "model_name": model_name,
        "accuracy": float(accuracy_score(y_test, y_pred)),
        "precision": float(precision_score(y_test, y_pred, zero_division=0)),
        "recall": float(recall_score(y_test, y_pred, zero_division=0)),
        "f1": float(f1_score(y_test, y_pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_test, y_proba)),
        "pr_auc": float(pr_auc),
        "classification_report": classification_report(y_test, y_pred, zero_division=0),
    }
    return report


def save_report(metrics_dict: Mapping, path: str | Path) -> None:
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    lines = ["=== MODEL REPORT ==="]
    for k, v in metrics_dict.items():
        lines.append(f"\n=== {k} ===")
        if isinstance(v, dict):
            for kk, vv in v.items():
                if isinstance(vv, (dict, list)):
                    lines.append(f"{kk}: {json.dumps(vv, indent=2)}")
                else:
                    lines.append(f"{kk}: {vv}")
        else:
            lines.append(str(v))

    out_path.write_text("\n".join(lines), encoding="utf-8")


def plot_confusion_matrix(y_true, y_pred, path: str | Path, title: str = "Confusion Matrix") -> None:
    cm = confusion_matrix(y_true, y_pred)
    plt.figure(figsize=(10, 6), dpi=300)
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues")
    plt.title(title)
    plt.xlabel("Predicted")
    plt.ylabel("True")
    plt.tight_layout()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(path, dpi=300)
    plt.close()


def plot_roc_curve(models_dict: Mapping[str, object], X_test, y_test, path: str | Path) -> None:
    plt.figure(figsize=(10, 6), dpi=300)
    for name, model in models_dict.items():
        y_proba = model.predict_proba(X_test)[:, 1] if hasattr(model, "predict_proba") else model.predict(X_test)
        fpr, tpr, _ = roc_curve(y_test, y_proba)
        auc_score = roc_auc_score(y_test, y_proba)
        plt.plot(fpr, tpr, label=f"{name} (AUC={auc_score:.3f})")

    plt.plot([0, 1], [0, 1], "k--", label="Random")
    plt.xlabel("False Positive Rate")
    plt.ylabel("True Positive Rate")
    plt.title("ROC Curve Comparison")
    plt.legend()
    plt.tight_layout()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(path, dpi=300)
    plt.close()


def plot_pr_curve(models_dict: Mapping[str, object], X_test, y_test, path: str | Path) -> None:
    plt.figure(figsize=(10, 6), dpi=300)
    for name, model in models_dict.items():
        y_proba = model.predict_proba(X_test)[:, 1] if hasattr(model, "predict_proba") else model.predict(X_test)
        p, r, _ = precision_recall_curve(y_test, y_proba)
        score = auc(r, p)
        plt.plot(r, p, label=f"{name} (PR-AUC={score:.3f})")

    plt.xlabel("Recall")
    plt.ylabel("Precision")
    plt.title("Precision-Recall Curve Comparison")
    plt.legend()
    plt.tight_layout()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(path, dpi=300)
    plt.close()
