from __future__ import annotations

import itertools
import json
import logging
import pickle
import random
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import shap
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from utils.data_loader import load_cardio_train, load_uci_combined  # noqa: E402
from utils.preprocessing import UCI_FEATURES  # noqa: E402

RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)
random.seed(RANDOM_STATE)

PLOT_DIR = Path(__file__).resolve().parent / "plots"
REPORT_PATH = ROOT / "reports" / "module_05_scenario_engine.txt"
BOUNDS_PATH = Path(__file__).resolve().parent / "feature_bounds.json"
MODEL_DIR = ROOT / "saved_models"

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
LOGGER = logging.getLogger(__name__)


@dataclass
class ScenarioResult:
    original_risk: float
    modified_risk: float
    delta: float
    shap_delta: Dict[str, float]


class ScenarioEngine:
    def __init__(self, stacking_model, preprocessor, xgb_model, feature_bounds: Dict[str, Dict[str, float]]):
        self.stacking_model = stacking_model
        self.preprocessor = preprocessor
        self.xgb_model = xgb_model
        self.feature_bounds = feature_bounds
        self.explainer = shap.TreeExplainer(xgb_model)

    def _to_frame(self, patient: Dict) -> pd.DataFrame:
        df = pd.DataFrame([patient])
        for f in UCI_FEATURES:
            if f not in df.columns:
                df[f] = 0
        return df[UCI_FEATURES]

    def _predict(self, df: pd.DataFrame) -> float:
        arr = self.preprocessor.transform(df)
        return float(self.stacking_model.predict_proba(arr)[0, 1])

    def _shap(self, df: pd.DataFrame) -> np.ndarray:
        arr = self.preprocessor.transform(df)
        shap_values = self.explainer.shap_values(arr)
        if isinstance(shap_values, list):
            shap_values = shap_values[1]
        return shap_values[0]

    def run_scenario(self, base_patient: Dict, modifications: Dict) -> Dict:
        original = self._to_frame(base_patient)
        modified = original.copy()
        for key, val in modifications.items():
            if key in modified.columns:
                modified.at[0, key] = val

        orig_risk = self._predict(original)
        mod_risk = self._predict(modified)

        orig_shap = self._shap(original)
        mod_shap = self._shap(modified)
        shap_delta = {f: float(mod_shap[i] - orig_shap[i]) for i, f in enumerate(UCI_FEATURES)}

        return {
            "original_risk": orig_risk,
            "modified_risk": mod_risk,
            "delta": float(mod_risk - orig_risk),
            "shap_delta": shap_delta,
            "modifications": modifications,
        }

    def batch_scenarios(self, base_patient: Dict, param_grid: Dict[str, List]) -> pd.DataFrame:
        keys = list(param_grid.keys())
        vals = [param_grid[k] for k in keys]
        records = []
        for combo in itertools.product(*vals):
            mods = dict(zip(keys, combo))
            result = self.run_scenario(base_patient, mods)
            records.append({**mods, **result})
        return pd.DataFrame(records)

    def sensitivity_analysis(self, base_patient: Dict, feature: str, steps: int = 20) -> pd.DataFrame:
        bounds = self.feature_bounds.get(feature, None)
        if bounds is None:
            raise KeyError(f"Feature {feature} bounds not found")
        values = np.linspace(bounds["min"], bounds["max"], steps)
        rows = []
        for v in values:
            res = self.run_scenario(base_patient, {feature: float(v)})
            rows.append({"feature": feature, "value": float(v), **res})
        return pd.DataFrame(rows)


def compute_feature_bounds(cardio_mapped: pd.DataFrame) -> Dict[str, Dict[str, float]]:
    bounds = {}
    for c in cardio_mapped.columns:
        bounds[c] = {
            "min": float(cardio_mapped[c].min()),
            "max": float(cardio_mapped[c].max()),
            "mean": float(cardio_mapped[c].mean()),
            "std": float(cardio_mapped[c].std(ddof=0)),
            "p25": float(cardio_mapped[c].quantile(0.25)),
            "p75": float(cardio_mapped[c].quantile(0.75)),
        }
    return bounds


def make_demo_patient(X: pd.DataFrame) -> Dict:
    row = X.quantile(0.9).to_dict()
    return {k: float(v) for k, v in row.items()}


def plot_sensitivity(df: pd.DataFrame, feature: str) -> None:
    plt.figure(figsize=(10, 6), dpi=300)
    plt.plot(df["value"], df["modified_risk"], marker="o")
    plt.xlabel(feature)
    plt.ylabel("Predicted Risk")
    plt.title(f"Sensitivity: Risk vs {feature}")
    plt.tight_layout()
    plt.savefig(PLOT_DIR / f"sensitivity_{feature}.png", dpi=300)
    plt.close()


def plot_tornado(engine: ScenarioEngine, base_patient: Dict, bounds: Dict[str, Dict[str, float]]) -> pd.DataFrame:
    rows = []
    for feature in UCI_FEATURES:
        low = bounds[feature]["p25"]
        high = bounds[feature]["p75"]
        low_r = engine.run_scenario(base_patient, {feature: low})["modified_risk"]
        high_r = engine.run_scenario(base_patient, {feature: high})["modified_risk"]
        rows.append({"feature": feature, "impact": abs(high_r - low_r), "low": low_r, "high": high_r})

    df = pd.DataFrame(rows).sort_values("impact", ascending=False).head(10)
    plt.figure(figsize=(10, 6), dpi=300)
    plt.barh(df["feature"][::-1], df["impact"][::-1], color="#2a9d8f")
    plt.xlabel("Absolute Risk Impact (P75-P25)")
    plt.ylabel("Feature")
    plt.title("Tornado Chart: Top Feature Impacts")
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "tornado_feature_impact.png", dpi=300)
    plt.close()
    return df


def plot_heatmap(engine: ScenarioEngine, base_patient: Dict, bounds: Dict[str, Dict[str, float]]) -> None:
    chol_vals = np.linspace(bounds["chol"]["p25"], bounds["chol"]["p75"], 20)
    bp_vals = np.linspace(bounds["trestbps"]["p25"], bounds["trestbps"]["p75"], 20)

    grid = np.zeros((len(chol_vals), len(bp_vals)))
    for i, c in enumerate(chol_vals):
        for j, bp in enumerate(bp_vals):
            r = engine.run_scenario(base_patient, {"chol": float(c), "trestbps": float(bp)})
            grid[i, j] = r["modified_risk"]

    plt.figure(figsize=(10, 6), dpi=300)
    sns.heatmap(grid, cmap="magma", xticklabels=np.round(bp_vals, 1), yticklabels=np.round(chol_vals, 1))
    plt.xlabel("trestbps")
    plt.ylabel("chol")
    plt.title("Risk Heatmap over (chol x trestbps)")
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "risk_heatmap_chol_trestbps.png", dpi=300)
    plt.close()


def main() -> None:
    PLOT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    stack_path = MODEL_DIR / "stacking_model.pkl"
    xgb_path = MODEL_DIR / "xgboost_model.pkl"
    prep_path = MODEL_DIR / "module01_preprocessor.joblib"
    if not (stack_path.exists() and xgb_path.exists() and prep_path.exists()):
        raise FileNotFoundError("Module 1 artifacts are required. Run Module 1 first.")

    stacking_model = joblib.load(stack_path)
    preprocessor = joblib.load(prep_path)
    with open(xgb_path, "rb") as f:
        xgb_model = pickle.load(f)

    X_cardio, _, _ = load_cardio_train()
    bounds = compute_feature_bounds(X_cardio)
    BOUNDS_PATH.write_text(json.dumps(bounds, indent=2), encoding="utf-8")

    X_uci, _ = load_uci_combined()
    base_patient = make_demo_patient(X_uci)

    engine = ScenarioEngine(stacking_model, preprocessor, xgb_model, bounds)

    sensitivity_results = {}
    for feature in tqdm(["chol", "trestbps", "age"], desc="Sensitivity analysis"):
        df = engine.sensitivity_analysis(base_patient, feature, steps=20)
        sensitivity_results[feature] = df
        plot_sensitivity(df, feature)

    tornado_df = plot_tornado(engine, base_patient, bounds)
    plot_heatmap(engine, base_patient, bounds)

    lines = ["=== MODULE 05: SCENARIO ENGINE ==="]
    lines.append("\n=== FEATURE BOUNDS ===")
    bounds_df = pd.DataFrame(bounds).T
    lines.append(bounds_df.to_string())

    lines.append("\n=== DEMO SENSITIVITY ANALYSIS (HIGH-RISK PATIENT) ===")
    for feature in ["chol", "trestbps", "age"]:
        lines.append(f"\nFeature: {feature}")
        lines.append(sensitivity_results[feature][["value", "modified_risk", "delta"]].head(20).to_string(index=False))

    lines.append("\n=== TORNADO TOP 10 ===")
    lines.append(tornado_df.to_string(index=False))

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    LOGGER.info("Module 05 complete")


if __name__ == "__main__":
    main()
