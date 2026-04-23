from __future__ import annotations

import logging
import random
import sys
from pathlib import Path

import joblib
import lime.lime_tabular
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from utils.data_loader import load_uci_combined  # noqa: E402
from utils.preprocessing import UCI_FEATURES  # noqa: E402
from sklearn.model_selection import train_test_split  # noqa: E402

RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)
random.seed(RANDOM_STATE)

MODEL_DIR = ROOT / "saved_models"
REPORT_PATH = ROOT / "reports" / "module_02_explainability.txt"
PLOT_DIR = Path(__file__).resolve().parent / "plots"

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
LOGGER = logging.getLogger(__name__)


def pick_representative_indices(prob: np.ndarray) -> dict[str, int]:
    sorted_idx = np.argsort(prob)
    low = int(sorted_idx[max(0, int(0.1 * len(sorted_idx)) - 1)])
    medium = int(sorted_idx[len(sorted_idx) // 2])
    high = int(sorted_idx[min(len(sorted_idx) - 1, int(0.9 * len(sorted_idx)))])
    return {"low": low, "medium": medium, "high": high}


def save_lime_bar(explanation, save_path: Path, title: str) -> list[tuple[str, float]]:
    weights = explanation.as_list()
    labels = [w[0] for w in weights]
    values = [w[1] for w in weights]

    plt.figure(figsize=(10, 6), dpi=300)
    colors = ["#2a9d8f" if v >= 0 else "#e76f51" for v in values]
    plt.barh(labels, values, color=colors)
    plt.title(title)
    plt.xlabel("Contribution")
    plt.tight_layout()
    plt.savefig(save_path, dpi=300)
    plt.close()
    return weights


def main() -> None:
    PLOT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    xgb_path = MODEL_DIR / "xgboost_model.pkl"
    stack_path = MODEL_DIR / "stacking_model.pkl"
    prep_path = MODEL_DIR / "module01_preprocessor.joblib"

    if not (xgb_path.exists() and stack_path.exists() and prep_path.exists()):
        raise FileNotFoundError("Module 1 model artifacts not found. Run Module 1 first.")

    LOGGER.info("Loading models and data")
    with open(xgb_path, "rb") as f:
        xgb_model = __import__("pickle").load(f)
    stacking_model = joblib.load(stack_path)
    preprocessor = joblib.load(prep_path)

    X, y = load_uci_combined()
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    X_train_arr = preprocessor.transform(X_train)
    X_test_arr = preprocessor.transform(X_test)
    X_train_df = pd.DataFrame(X_train_arr, columns=UCI_FEATURES, index=X_train.index)
    X_test_df = pd.DataFrame(X_test_arr, columns=UCI_FEATURES, index=X_test.index)

    LOGGER.info("Computing SHAP values")
    explainer = shap.TreeExplainer(xgb_model)
    shap_values = explainer.shap_values(X_test_df)
    np.save(Path(__file__).resolve().parent / "shap_values.npy", shap_values)

    if isinstance(shap_values, list):
        shap_for_plots = shap_values[1]
    else:
        shap_for_plots = shap_values

    mean_abs_shap = np.abs(shap_for_plots).mean(axis=0)
    top_idx = np.argsort(mean_abs_shap)[::-1]
    top_features = [UCI_FEATURES[i] for i in top_idx[:10]]

    plt.figure(figsize=(10, 6), dpi=300)
    shap.summary_plot(shap_for_plots, X_test_df, show=False)
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "shap_beeswarm_summary.png", dpi=300, bbox_inches="tight")
    plt.close()

    plt.figure(figsize=(10, 6), dpi=300)
    shap.summary_plot(shap_for_plots, X_test_df, plot_type="bar", show=False)
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "shap_global_bar.png", dpi=300, bbox_inches="tight")
    plt.close()

    probs = stacking_model.predict_proba(X_test_df)[:, 1]
    reps = pick_representative_indices(probs)

    local_summaries = {}
    LOGGER.info("Generating local SHAP and LIME explanations")
    lime_explainer = lime.lime_tabular.LimeTabularExplainer(
        training_data=X_train_df.values,
        feature_names=UCI_FEATURES,
        class_names=["No Disease", "Disease"],
        mode="classification",
        random_state=RANDOM_STATE,
    )

    for level, idx in tqdm(reps.items(), desc="Explaining representative patients"):
        patient_row = X_test_df.iloc[idx]
        shap_row = shap_for_plots[idx]

        exp = shap.Explanation(
            values=shap_row,
            base_values=explainer.expected_value,
            data=patient_row.values,
            feature_names=UCI_FEATURES,
        )

        plt.figure(figsize=(10, 6), dpi=300)
        shap.plots.waterfall(exp, show=False, max_display=10)
        plt.tight_layout()
        plt.savefig(PLOT_DIR / f"shap_waterfall_{level}.png", dpi=300, bbox_inches="tight")
        plt.close()

        force_html = shap.force_plot(
            explainer.expected_value,
            shap_row,
            patient_row,
            feature_names=UCI_FEATURES,
            matplotlib=False,
        )
        shap.save_html(str(PLOT_DIR / f"shap_force_{level}.html"), force_html)

        lime_exp = lime_explainer.explain_instance(
            patient_row.values,
            stacking_model.predict_proba,
            num_features=10,
        )
        lime_exp.save_to_file(str(PLOT_DIR / f"lime_explanation_{level}.html"))
        lime_weights = save_lime_bar(
            lime_exp,
            PLOT_DIR / f"lime_bar_{level}.png",
            title=f"LIME Feature Contributions ({level}-risk sample)",
        )

        top_local = sorted(zip(UCI_FEATURES, shap_row), key=lambda x: abs(x[1]), reverse=True)[:10]
        local_summaries[level] = {
            "probability": float(probs[idx]),
            "top_shap": [(f, float(v)) for f, v in top_local],
            "lime_top": [(f, float(v)) for f, v in lime_weights],
        }

    for feat in top_features[:3]:
        plt.figure(figsize=(10, 6), dpi=300)
        shap.dependence_plot(feat, shap_for_plots, X_test_df, show=False)
        plt.tight_layout()
        plt.savefig(PLOT_DIR / f"shap_dependence_{feat}.png", dpi=300, bbox_inches="tight")
        plt.close()

    lines = ["=== MODULE 02: EXPLAINABILITY ==="]
    lines.append("\n=== TOP 10 GLOBAL FEATURES BY MEAN |SHAP| ===")
    for feat in top_features[:10]:
        lines.append(f"- {feat}: {float(mean_abs_shap[UCI_FEATURES.index(feat)]):.6f}")

    lines.append("\n=== PER-PATIENT SUMMARIES ===")
    for level in ["low", "medium", "high"]:
        lines.append(f"\n{level.upper()} RISK PATIENT")
        lines.append(f"Predicted risk: {local_summaries[level]['probability']:.6f}")
        lines.append("Top SHAP features:")
        for f_name, value in local_summaries[level]["top_shap"][:10]:
            lines.append(f"- {f_name}: {value:.6f}")
        lines.append("Top LIME features:")
        for f_name, value in local_summaries[level]["lime_top"][:10]:
            lines.append(f"- {f_name}: {value:.6f}")

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    LOGGER.info("Module 02 complete")


if __name__ == "__main__":
    main()
