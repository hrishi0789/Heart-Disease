from __future__ import annotations

import logging
import pickle
import random
import sys
from pathlib import Path
from typing import Dict

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from fairlearn.metrics import (
    MetricFrame,
    demographic_parity_difference,
    equalized_odds_difference,
    false_negative_rate,
    false_positive_rate,
)
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from utils.data_loader import load_uci_combined  # noqa: E402
from utils.preprocessing import bin_age, map_cdc_to_uci  # noqa: E402

RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)
random.seed(RANDOM_STATE)

MODEL_DIR = ROOT / "saved_models"
REPORT_PATH = ROOT / "reports" / "module_15_fairness.txt"
PLOT_DIR = Path(__file__).resolve().parent / "plots"
CSV_PATH = Path(__file__).resolve().parent / "fairness_report.csv"

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
LOGGER = logging.getLogger(__name__)


def per_group_metrics(y_true, y_pred, group: pd.Series, group_name: str) -> pd.DataFrame:
    rows = []
    for g in sorted(group.astype(str).unique()):
        mask = group.astype(str) == g
        if mask.sum() == 0:
            continue
        rows.append(
            {
                "group_type": group_name,
                "group": g,
                "count": int(mask.sum()),
                "accuracy": float(accuracy_score(y_true[mask], y_pred[mask])),
                "precision": float(precision_score(y_true[mask], y_pred[mask], zero_division=0)),
                "recall": float(recall_score(y_true[mask], y_pred[mask], zero_division=0)),
                "f1": float(f1_score(y_true[mask], y_pred[mask], zero_division=0)),
                "fpr": float(false_positive_rate(y_true[mask], y_pred[mask])),
                "fnr": float(false_negative_rate(y_true[mask], y_pred[mask])),
            }
        )
    return pd.DataFrame(rows)


def radar_plot(group_df: pd.DataFrame, save_path: Path) -> None:
    # Use top 6 groups by support for readability.
    df = group_df.sort_values("count", ascending=False).head(6).copy()
    metrics = ["accuracy", "precision", "recall", "f1", "fpr", "fnr"]

    angles = np.linspace(0, 2 * np.pi, len(metrics), endpoint=False)
    angles = np.concatenate([angles, [angles[0]]])

    plt.figure(figsize=(10, 6), dpi=300)
    ax = plt.subplot(111, polar=True)
    for _, row in df.iterrows():
        vals = [row[m] for m in metrics]
        vals = np.concatenate([vals, [vals[0]]])
        ax.plot(angles, vals, linewidth=2, label=f"{row['group_type']}={row['group']}")
        ax.fill(angles, vals, alpha=0.08)

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(metrics)
    ax.set_title("Fairness Metric Radar Across Groups")
    ax.legend(loc="upper right", bbox_to_anchor=(1.45, 1.15))
    plt.tight_layout()
    plt.savefig(save_path, dpi=300)
    plt.close()


def main() -> None:
    PLOT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    stack_path = MODEL_DIR / "stacking_model.pkl"
    prep_path = MODEL_DIR / "module01_preprocessor.joblib"
    if not (stack_path.exists() and prep_path.exists()):
        raise FileNotFoundError("Module 1 artifacts missing. Run Module 1 first.")

    stacking = joblib.load(stack_path)
    preprocessor = joblib.load(prep_path)

    cdc_path = ROOT / "heart_2020_cleaned.csv"
    if not cdc_path.exists():
        cdc_path = ROOT / "data" / "heart_2020_cleaned.csv"
    cdc_raw = pd.read_csv(cdc_path)

    X_cdc, y_cdc = map_cdc_to_uci(cdc_raw)
    X_cdc_t = preprocessor.transform(X_cdc)

    y_pred_cdc = stacking.predict(X_cdc_t)

    # Fairlearn MetricFrame with sensitive features.
    metrics = {
        "accuracy": accuracy_score,
        "precision": lambda yt, yp: precision_score(yt, yp, zero_division=0),
        "recall": lambda yt, yp: recall_score(yt, yp, zero_division=0),
        "f1": lambda yt, yp: f1_score(yt, yp, zero_division=0),
        "fpr": false_positive_rate,
        "fnr": false_negative_rate,
    }

    cdc_group = cdc_raw[["Sex", "AgeCategory", "Race"]].astype(str)
    combo_sensitive = cdc_group["Sex"] + "|" + cdc_group["AgeCategory"] + "|" + cdc_group["Race"]

    metric_frame = MetricFrame(metrics=metrics, y_true=y_cdc, y_pred=y_pred_cdc, sensitive_features=combo_sensitive)

    dp_diff = float(demographic_parity_difference(y_cdc, y_pred_cdc, sensitive_features=combo_sensitive))
    eo_diff = float(equalized_odds_difference(y_cdc, y_pred_cdc, sensitive_features=combo_sensitive))

    sex_df = per_group_metrics(y_cdc.values, y_pred_cdc, cdc_raw["Sex"], "Sex")
    age_df = per_group_metrics(y_cdc.values, y_pred_cdc, cdc_raw["AgeCategory"], "AgeCategory")
    race_df = per_group_metrics(y_cdc.values, y_pred_cdc, cdc_raw["Race"], "Race")

    # Secondary UCI fairness checks by sex and age bins.
    X_uci, y_uci = load_uci_combined()
    X_uci_t = preprocessor.transform(X_uci)
    y_pred_uci = stacking.predict(X_uci_t)

    uci_sex_df = per_group_metrics(y_uci.values, y_pred_uci, X_uci["sex"], "uci_sex")
    age_bins = bin_age(X_uci["age"]).astype(str)
    uci_age_df = per_group_metrics(y_uci.values, y_pred_uci, age_bins, "uci_age_group")

    full_metrics = pd.concat([sex_df, age_df, race_df, uci_sex_df, uci_age_df], ignore_index=True)
    full_metrics["high_risk_fairness_concern"] = full_metrics["recall"] < 0.70
    full_metrics.to_csv(CSV_PATH, index=False)

    # Plot 1: Recall by Sex x Race.
    recall_sex_race = (
        cdc_raw.assign(y_true=y_cdc.values, y_pred=y_pred_cdc)
        .groupby(["Sex", "Race"]) 
        .apply(lambda d: recall_score(d["y_true"], d["y_pred"], zero_division=0))
        .reset_index(name="recall")
    )
    pivot_rr = recall_sex_race.pivot(index="Race", columns="Sex", values="recall").fillna(0)
    fig, ax = plt.subplots(figsize=(12, 6), dpi=300)
    pivot_rr.plot(kind="bar", ax=ax)
    plt.title("Recall by Sex x Race")
    plt.ylabel("Recall")
    plt.xlabel("Race")
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "recall_by_sex_race.png", dpi=300)
    plt.close()

    # Plot 2: Precision by AgeCategory.
    age_df_sorted = age_df.sort_values("group")
    plt.figure(figsize=(12, 6), dpi=300)
    plt.bar(age_df_sorted["group"], age_df_sorted["precision"], color="#2a9d8f")
    plt.xticks(rotation=35, ha="right")
    plt.title("Precision by AgeCategory")
    plt.ylabel("Precision")
    plt.xlabel("AgeCategory")
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "precision_by_agecategory.png", dpi=300)
    plt.close()

    # Plot 3: Radar chart.
    radar_plot(full_metrics, PLOT_DIR / "fairness_radar.png")

    # Plot 4: FPR vs FNR scatter.
    plt.figure(figsize=(10, 6), dpi=300)
    for _, row in full_metrics.iterrows():
        plt.scatter(row["fpr"], row["fnr"], s=60)
        plt.annotate(f"{row['group_type']}:{row['group']}", (row["fpr"], row["fnr"]), fontsize=7)
    plt.xlabel("FPR")
    plt.ylabel("FNR")
    plt.title("FPR vs FNR Across Demographic Groups")
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "fpr_fnr_scatter.png", dpi=300)
    plt.close()

    recall_gap_uci = float(uci_age_df["recall"].max() - uci_age_df["recall"].min())
    accuracy_gap_uci = float(uci_age_df["accuracy"].max() - uci_age_df["accuracy"].min())

    concerns = full_metrics[full_metrics["high_risk_fairness_concern"]]

    lines = ["=== MODULE 15: ETHICAL AI & BIAS ANALYSIS ==="]
    lines.append("\n=== DISAGGREGATED METRICS TABLE ===")
    lines.append(full_metrics.to_string(index=False))

    lines.append("\n=== AGGREGATED FAIRNESS GAPS ===")
    lines.append(f"Demographic Parity Difference: {dp_diff:.6f}")
    lines.append(f"Equalized Odds Difference: {eo_diff:.6f}")
    lines.append(f"Secondary UCI recall gap (age groups): {recall_gap_uci:.6f}")
    lines.append(f"Secondary UCI accuracy gap (age groups): {accuracy_gap_uci:.6f}")

    lines.append("\n=== IDENTIFIED FAIRNESS CONCERNS (recall < 0.70) ===")
    if concerns.empty:
        lines.append("No high-risk fairness concern groups found under current threshold.")
    else:
        for _, row in concerns.iterrows():
            lines.append(
                f"- {row['group_type']}={row['group']} | recall={row['recall']:.4f} | count={int(row['count'])}"
            )

    lines.append("\n=== RECOMMENDATIONS FOR BIAS MITIGATION ===")
    lines.append("1. Reweight training instances for underperforming groups with low recall.")
    lines.append("2. Apply post-processing threshold optimization per demographic subgroup with clinical validation.")
    lines.append("3. Collect additional representative samples for low-recall groups and re-train with fairness constraints.")

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    LOGGER.info("Module 15 complete")


if __name__ == "__main__":
    main()
