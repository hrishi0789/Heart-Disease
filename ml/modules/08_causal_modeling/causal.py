from __future__ import annotations

import json
import logging
import random
import sys
from pathlib import Path
from typing import Dict, List

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
import seaborn as sns
from dowhy import CausalModel
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)
random.seed(RANDOM_STATE)

REPORT_PATH = ROOT / "reports" / "module_08_causal_modeling.txt"
PLOT_DIR = Path(__file__).resolve().parent / "plots"

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
LOGGER = logging.getLogger(__name__)


def load_cardio_primary(root: Path) -> pd.DataFrame:
    path = root / "cardio_train.csv"
    if not path.exists():
        path = root / "data" / "cardio_train.csv"
    df = pd.read_csv(path, sep=";")
    df["BMI"] = df["weight"] / ((df["height"] / 100.0) ** 2)
    out = pd.DataFrame(
        {
            "smoking": df["smoke"].astype(int),
            "cholesterol": df["cholesterol"].astype(float),
            "cardio": df["cardio"].astype(int),
            "BMI": df["BMI"].astype(float),
            "ap_hi": df["ap_hi"].astype(float),
            "age": (df["age"] / 365.25).astype(float),
            "physical_activity": df["active"].astype(int),
            "alcohol": df["alco"].astype(int),
        }
    )
    out["bmi_reduction_treat"] = (out["BMI"] > 30).astype(int)
    return out


def load_cdc_secondary(root: Path) -> pd.DataFrame:
    path = root / "heart_2020_cleaned.csv"
    if not path.exists():
        path = root / "data" / "heart_2020_cleaned.csv"
    df = pd.read_csv(path)

    diabetic = df["Diabetic"].astype(str).str.lower().isin(["yes", "yes (during pregnancy)"]).astype(int)
    out = pd.DataFrame(
        {
            "smoking": (df["Smoking"].astype(str).str.lower() == "yes").astype(int),
            "cholesterol": diabetic + (df["BMI"] > 30).astype(int),
            "cardio": (df["HeartDisease"].astype(str).str.lower() == "yes").astype(int),
            "BMI": df["BMI"].astype(float),
            "ap_hi": 115 + 0.8 * df["PhysicalHealth"].astype(float),
            "age": df["AgeCategory"],
            "physical_activity": (df["PhysicalActivity"].astype(str).str.lower() == "yes").astype(int),
            "alcohol": (df["AlcoholDrinking"].astype(str).str.lower() == "yes").astype(int),
        }
    )
    age_map = {
        "18-24": 21,
        "25-29": 27,
        "30-34": 32,
        "35-39": 37,
        "40-44": 42,
        "45-49": 47,
        "50-54": 52,
        "55-59": 57,
        "60-64": 62,
        "65-69": 67,
        "70-74": 72,
        "75-79": 77,
        "80 or older": 83,
    }
    out["age"] = out["age"].map(age_map).fillna(55)
    out["bmi_reduction_treat"] = (out["BMI"] > 30).astype(int)
    return out


def causal_dag_gml() -> str:
    return """
    digraph {
        smoking -> cholesterol;
        cholesterol -> cardio;
        BMI -> ap_hi;
        ap_hi -> cardio;
        BMI -> bmi_reduction_treat;
        bmi_reduction_treat -> cardio;
        age -> cardio;
        physical_activity -> BMI;
        alcohol -> BMI;
        age -> smoking;
        age -> physical_activity;
        age -> alcohol;
        age -> bmi_reduction_treat;
        smoking -> bmi_reduction_treat;
        physical_activity -> bmi_reduction_treat;
        alcohol -> bmi_reduction_treat;
    }
    """


def estimate_ate(df: pd.DataFrame, treatment: str, outcome: str, common_causes: List[str]) -> Dict:
    model = CausalModel(
        data=df,
        treatment=treatment,
        outcome=outcome,
        common_causes=common_causes,
        graph=causal_dag_gml(),
    )
    estimand = model.identify_effect(proceed_when_unidentifiable=True)
    estimate = model.estimate_effect(estimand, method_name="backdoor.linear_regression")

    refuters = {}
    refuter_specs = [
        ("random_common_cause", {}),
        ("placebo_treatment_refuter", {"placebo_type": "permute"}),
        ("data_subset_refuter", {"subset_fraction": 0.8}),
        ("add_unobserved_common_cause", {"confounders_effect_on_treatment": "binary_flip", "confounders_effect_on_outcome": "linear"}),
    ]
    for ref_name, kwargs in refuter_specs:
        try:
            ref = model.refute_estimate(estimand, estimate, method_name=ref_name, **kwargs)
            p_value = getattr(ref, "p_value", np.nan)
            refuters[ref_name] = {
                "refutation": str(ref),
                "p_value": float(p_value) if p_value is not None and p_value == p_value else np.nan,
                "passed": bool((p_value is None) or (p_value > 0.05)),
            }
        except Exception as exc:
            refuters[ref_name] = {"refutation": f"Failed: {exc}", "p_value": np.nan, "passed": False}

    ci = estimate.get_confidence_intervals()
    if hasattr(ci, "tolist"):
        ci = ci.tolist()

    return {
        "ate": float(estimate.value),
        "ci": ci,
        "estimand": str(estimand),
        "refuters": refuters,
    }


def plot_dag() -> None:
    g = nx.DiGraph()
    g.add_edges_from(
        [
            ("smoking", "cholesterol"),
            ("cholesterol", "cardio"),
            ("BMI", "ap_hi"),
            ("ap_hi", "cardio"),
            ("BMI", "bmi_reduction_treat"),
            ("bmi_reduction_treat", "cardio"),
            ("age", "cardio"),
            ("physical_activity", "BMI"),
            ("alcohol", "BMI"),
        ]
    )
    plt.figure(figsize=(10, 6), dpi=300)
    pos = nx.spring_layout(g, seed=RANDOM_STATE)
    nx.draw_networkx(g, pos, with_labels=True, node_color="#90caf9", node_size=2200, arrowsize=20)
    plt.title("Causal DAG for Cardiovascular Risk")
    plt.axis("off")
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "causal_dag.png", dpi=300)
    plt.close()


def main() -> None:
    PLOT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    primary = load_cardio_primary(ROOT)
    secondary = load_cdc_secondary(ROOT)

    interventions = [
        {
            "name": "smoking_1_to_0",
            "treatment": "smoking",
            "common_causes": ["age", "physical_activity", "alcohol", "BMI"],
        },
        {
            "name": "physical_activity_0_to_1",
            "treatment": "physical_activity",
            "common_causes": ["age", "smoking", "alcohol", "BMI"],
        },
        {
            "name": "bmi_reduction_gt30_to_lt25",
            "treatment": "bmi_reduction_treat",
            "common_causes": ["age", "smoking", "physical_activity", "alcohol"],
        },
    ]

    results_primary = {}
    for spec in tqdm(interventions, desc="Estimating primary ATEs"):
        results_primary[spec["name"]] = estimate_ate(
            primary,
            treatment=spec["treatment"],
            outcome="cardio",
            common_causes=spec["common_causes"],
        )

    smoking_secondary = estimate_ate(
        secondary,
        treatment="smoking",
        outcome="cardio",
        common_causes=["age", "physical_activity", "alcohol", "BMI"],
    )

    plot_dag()

    ate_df = pd.DataFrame(
        [
            {
                "intervention": k,
                "dataset": "cardio_train",
                "ate": v["ate"],
            }
            for k, v in results_primary.items()
        ]
        + [{"intervention": "smoking_1_to_0", "dataset": "heart_2020", "ate": smoking_secondary["ate"]}]
    )

    plt.figure(figsize=(10, 6), dpi=300)
    sns.barplot(data=ate_df, x="intervention", y="ate", hue="dataset")
    plt.title("ATE Estimates Across Interventions")
    plt.ylabel("Average Treatment Effect")
    plt.xlabel("Intervention")
    plt.xticks(rotation=20)
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "ate_bar_chart.png", dpi=300)
    plt.close()

    ref_rows = []
    for k, v in results_primary.items():
        for ref_name, ref_data in v["refuters"].items():
            ref_rows.append({"intervention": k, "refuter": ref_name, "p_value": ref_data["p_value"]})

    ref_df = pd.DataFrame(ref_rows)
    heat = ref_df.pivot(index="intervention", columns="refuter", values="p_value")
    plt.figure(figsize=(10, 6), dpi=300)
    sns.heatmap(heat, annot=True, fmt=".3f", cmap="viridis")
    plt.title("Refutation Test p-values")
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "refutation_heatmap.png", dpi=300)
    plt.close()

    lines = ["=== MODULE 08: CAUSAL MODELING ==="]
    lines.append("\n=== ATE ESTIMATES (PRIMARY: cardio_train) ===")
    for intervention, res in results_primary.items():
        lines.append(f"\nIntervention: {intervention}")
        lines.append(f"ATE: {res['ate']:.6f}")
        lines.append(f"CI: {res['ci']}")

    lines.append("\n=== SECONDARY DATASET (heart_2020_cleaned) ===")
    lines.append(f"Smoking ATE: {smoking_secondary['ate']:.6f}")
    lines.append(f"CI: {smoking_secondary['ci']}")

    lines.append("\n=== REFUTATION TESTS ===")
    for intervention, res in results_primary.items():
        lines.append(f"\nIntervention: {intervention}")
        for ref_name, ref_data in res["refuters"].items():
            lines.append(
                f"- {ref_name}: p_value={ref_data['p_value']}, pass={ref_data['passed']}"
            )

    lines.append("\n=== INTERPRETATION ===")
    lines.append(
        "Negative ATE implies the intervention decreases cardiovascular risk probability. Positive ATE implies risk increase under treatment coding."
    )
    lines.append(
        "Refuter p-values above 0.05 are treated as robustness support; low p-values indicate sensitivity to assumptions."
    )

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")

    (Path(__file__).resolve().parent / "causal_results.json").write_text(
        json.dumps({"primary": results_primary, "secondary_smoking": smoking_secondary}, indent=2, default=str),
        encoding="utf-8",
    )

    LOGGER.info("Module 08 complete")


if __name__ == "__main__":
    main()
