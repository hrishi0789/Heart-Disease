from __future__ import annotations

import json
import logging
import random
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.neighbors import NearestNeighbors
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from utils.data_loader import load_uci_combined  # noqa: E402

RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)
random.seed(RANDOM_STATE)

MODEL_DIR = ROOT / "saved_models"
REPORT_PATH = ROOT / "reports" / "module_13_recommendations.txt"
PLOT_DIR = Path(__file__).resolve().parent / "plots"

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
LOGGER = logging.getLogger(__name__)


@dataclass
class Recommendation:
    text: str
    source: str
    estimated_impact: float


class RecommendationEngine:
    def __init__(self, cdc_df: pd.DataFrame, uci_df: pd.DataFrame):
        self.cdc_df = cdc_df.copy()
        self.uci_df = uci_df.copy()
        self.neighbor_features = [
            "BMI",
            "Smoking",
            "AlcoholDrinking",
            "PhysicalActivity",
            "SleepTime",
            "MentalHealth",
            "PhysicalHealth",
        ]
        self.nn = NearestNeighbors(n_neighbors=5, metric="cosine")
        self.healthy_neighbors = None
        self.healthy_matrix = None
        self.rules = self._build_rules()
        self._fit_neighbors()

    def _as_binary(self, s: pd.Series) -> pd.Series:
        return (s.astype(str).str.lower() == "yes").astype(int)

    def _fit_neighbors(self) -> None:
        df = self.cdc_df.copy()
        for col in ["Smoking", "AlcoholDrinking", "PhysicalActivity", "Stroke", "KidneyDisease", "SkinCancer"]:
            if col in df.columns:
                df[col] = self._as_binary(df[col])

        healthy = df[
            (df["HeartDisease"].astype(str).str.lower() == "no")
            & (df["Stroke"] == 0)
            & (df["KidneyDisease"] == 0)
            & (df["SkinCancer"] == 0)
        ].copy()

        healthy = healthy.dropna(subset=self.neighbor_features)
        self.healthy_neighbors = healthy
        self.healthy_matrix = healthy[self.neighbor_features].astype(float).values
        self.nn.fit(self.healthy_matrix)

    def _build_rules(self) -> List[Dict]:
        return [
            {"name": "chol_high", "condition": lambda p: p.get("chol", 0) > 240, "text": "Consult dietitian for cholesterol management", "impact": 0.14},
            {"name": "bp_high", "condition": lambda p: p.get("trestbps", 0) > 140, "text": "Seek blood pressure evaluation", "impact": 0.13},
            {"name": "bmi_obese", "condition": lambda p: p.get("BMI", p.get("bmi", 0)) > 30, "text": "Target 5-10% weight reduction over next 6 months", "impact": 0.12},
            {"name": "fbs_high", "condition": lambda p: p.get("fbs", 0) == 1 or p.get("glucose", 0) > 120, "text": "Monitor fasting blood sugar and HbA1c", "impact": 0.10},
            {"name": "sedentary", "condition": lambda p: p.get("PhysicalActivity", 1) in [0, "No", "no"], "text": "Increase moderate exercise to 150 minutes/week", "impact": 0.11},
            {"name": "smoking", "condition": lambda p: p.get("Smoking", 0) in [1, "Yes", "yes"], "text": "Enroll in smoking cessation program", "impact": 0.15},
            {"name": "alcohol", "condition": lambda p: p.get("AlcoholDrinking", 0) in [1, "Yes", "yes"], "text": "Reduce alcohol intake to guideline limits", "impact": 0.07},
            {"name": "poor_sleep", "condition": lambda p: p.get("SleepTime", 8) < 6, "text": "Improve sleep duration to 7-8 hours/night", "impact": 0.06},
            {"name": "mental_stress", "condition": lambda p: p.get("MentalHealth", 0) > 10, "text": "Start stress management and counseling support", "impact": 0.05},
            {"name": "physical_health", "condition": lambda p: p.get("PhysicalHealth", 0) > 10, "text": "Schedule comprehensive physical rehabilitation review", "impact": 0.05},
            {"name": "low_thalach", "condition": lambda p: p.get("thalach", 200) < 130, "text": "Add supervised cardio fitness sessions", "impact": 0.08},
            {"name": "exang", "condition": lambda p: p.get("exang", 0) == 1, "text": "Request exercise stress test follow-up", "impact": 0.09},
            {"name": "oldpeak", "condition": lambda p: p.get("oldpeak", 0) > 1.5, "text": "Review ischemia indicators with cardiologist", "impact": 0.08},
            {"name": "age_high", "condition": lambda p: p.get("age", 0) > 60, "text": "Increase cardiovascular screening frequency", "impact": 0.04},
            {"name": "male_highrisk", "condition": lambda p: p.get("sex", p.get("Sex", "Female")) in [1, "Male", "male"], "text": "Maintain annual lipid and BP risk panel", "impact": 0.03},
        ]

    def _neighbor_recommendations(self, patient: Dict) -> List[Recommendation]:
        row = np.array(
            [
                float(patient.get("BMI", patient.get("bmi", 27))),
                float(patient.get("Smoking", patient.get("smoking", 0))),
                float(patient.get("AlcoholDrinking", patient.get("alcohol", 0))),
                float(patient.get("PhysicalActivity", patient.get("active", 1))),
                float(patient.get("SleepTime", 7)),
                float(patient.get("MentalHealth", 0)),
                float(patient.get("PhysicalHealth", 0)),
            ]
        ).reshape(1, -1)

        _, idx = self.nn.kneighbors(row)
        neighbors = self.healthy_neighbors.iloc[idx[0]]

        recs = []
        if float(patient.get("Smoking", patient.get("smoking", 0))) > neighbors["Smoking"].astype(int).mean():
            recs.append(Recommendation("Match healthy peers by reducing smoking behavior", "neighbors", 0.12))
        if float(patient.get("AlcoholDrinking", patient.get("alcohol", 0))) > neighbors["AlcoholDrinking"].astype(int).mean():
            recs.append(Recommendation("Align alcohol use with healthy-neighbor profile", "neighbors", 0.07))
        if float(patient.get("PhysicalActivity", patient.get("active", 1))) < neighbors["PhysicalActivity"].astype(int).mean():
            recs.append(Recommendation("Increase weekly physical activity to healthy-neighbor levels", "neighbors", 0.11))
        if float(patient.get("SleepTime", 7)) < neighbors["SleepTime"].mean():
            recs.append(Recommendation("Increase sleep duration toward healthy-neighbor average", "neighbors", 0.05))
        if float(patient.get("BMI", patient.get("bmi", 27))) > neighbors["BMI"].mean():
            recs.append(Recommendation("Reduce BMI toward healthy-neighbor average", "neighbors", 0.10))

        return recs

    def _rule_recommendations(self, patient: Dict) -> List[Recommendation]:
        out = []
        for rule in self.rules:
            try:
                if rule["condition"](patient):
                    out.append(Recommendation(rule["text"], "rules", rule["impact"]))
            except Exception:
                continue
        return out

    def recommend(self, patient: Dict) -> List[Recommendation]:
        recs = self._rule_recommendations(patient) + self._neighbor_recommendations(patient)

        dedup = {}
        for rec in recs:
            if rec.text not in dedup or rec.estimated_impact > dedup[rec.text].estimated_impact:
                dedup[rec.text] = rec

        merged = sorted(dedup.values(), key=lambda x: x.estimated_impact, reverse=True)
        return merged


def main() -> None:
    PLOT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    cdc_path = ROOT / "heart_2020_cleaned.csv"
    if not cdc_path.exists():
        cdc_path = ROOT / "data" / "heart_2020_cleaned.csv"
    if not cdc_path.exists():
        raise FileNotFoundError("heart_2020_cleaned.csv not found")

    cdc_df = pd.read_csv(cdc_path)
    X_uci, _ = load_uci_combined()
    uci_df = X_uci.copy()

    engine = RecommendationEngine(cdc_df, uci_df)
    joblib.dump(engine.nn, MODEL_DIR / "nn_recommender.pkl")

    # Demo patients.
    sample_patients = [
        {
            "age": 63,
            "sex": 1,
            "chol": 260,
            "trestbps": 152,
            "fbs": 1,
            "BMI": 33,
            "Smoking": 1,
            "AlcoholDrinking": 1,
            "PhysicalActivity": 0,
            "SleepTime": 5,
            "MentalHealth": 12,
            "PhysicalHealth": 14,
            "thalach": 122,
            "exang": 1,
            "oldpeak": 2.1,
        },
        {
            "age": 51,
            "sex": 0,
            "chol": 228,
            "trestbps": 135,
            "fbs": 0,
            "BMI": 28,
            "Smoking": 0,
            "AlcoholDrinking": 0,
            "PhysicalActivity": 1,
            "SleepTime": 7,
            "MentalHealth": 4,
            "PhysicalHealth": 3,
            "thalach": 148,
            "exang": 0,
            "oldpeak": 1.2,
        },
        {
            "age": 70,
            "sex": 1,
            "chol": 289,
            "trestbps": 165,
            "fbs": 1,
            "BMI": 31,
            "Smoking": 1,
            "AlcoholDrinking": 0,
            "PhysicalActivity": 0,
            "SleepTime": 6,
            "MentalHealth": 8,
            "PhysicalHealth": 15,
            "thalach": 115,
            "exang": 1,
            "oldpeak": 2.5,
        },
    ]

    demo_outputs = []
    rec_frequency = {}

    for i, patient in enumerate(tqdm(sample_patients, desc="Generating recommendations"), start=1):
        recs = engine.recommend(patient)
        demo_outputs.append((i, recs))
        for rec in recs:
            rec_frequency[rec.text] = rec_frequency.get(rec.text, 0) + 1

    # PCA visualization with query patient highlighted.
    healthy = engine.healthy_neighbors.copy()
    for col in ["Smoking", "AlcoholDrinking", "PhysicalActivity"]:
        healthy[col] = (healthy[col].astype(str).str.lower() == "yes").astype(int)

    Xh = healthy[engine.neighbor_features].astype(float).values
    pca = PCA(n_components=2, random_state=RANDOM_STATE)
    emb = pca.fit_transform(Xh)

    plt.figure(figsize=(10, 6), dpi=300)
    plt.scatter(emb[:, 0], emb[:, 1], alpha=0.15, label="Healthy neighbors")

    q = sample_patients[0]
    q_vec = np.array(
        [
            q["BMI"],
            q["Smoking"],
            q["AlcoholDrinking"],
            q["PhysicalActivity"],
            q["SleepTime"],
            q["MentalHealth"],
            q["PhysicalHealth"],
        ]
    ).reshape(1, -1)
    q_emb = pca.transform(q_vec)
    plt.scatter(q_emb[:, 0], q_emb[:, 1], color="red", s=120, label="Query patient")
    plt.title("Healthy Neighbor Cluster (PCA 2D)")
    plt.xlabel("PC1")
    plt.ylabel("PC2")
    plt.legend()
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "healthy_neighbors_pca.png", dpi=300)
    plt.close()

    freq_df = pd.DataFrame(
        sorted(rec_frequency.items(), key=lambda x: x[1], reverse=True),
        columns=["recommendation", "count"],
    ).head(12)

    plt.figure(figsize=(12, 6), dpi=300)
    plt.barh(freq_df["recommendation"][::-1], freq_df["count"][::-1], color="#2a9d8f")
    plt.title("Recommendation Frequency Across Demo Patients")
    plt.xlabel("Frequency")
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "recommendation_frequency.png", dpi=300)
    plt.close()

    lines = ["=== MODULE 13: PERSONALIZED RECOMMENDATION ENGINE ==="]
    lines.append("\n=== RULE TABLE (15 RULES) ===")
    for rule in engine.rules:
        lines.append(f"- {rule['name']}: impact={rule['impact']:.3f}, recommendation={rule['text']}")

    lines.append("\n=== DEMO OUTPUT FOR 3 SAMPLE PATIENTS ===")
    for pid, recs in demo_outputs:
        lines.append(f"\nPatient {pid}")
        for rec in recs:
            lines.append(f"- [{rec.source}] impact={rec.estimated_impact:.3f} -> {rec.text}")

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")

    (Path(__file__).resolve().parent / "recommendation_debug.json").write_text(
        json.dumps({"top_frequency": rec_frequency}, indent=2),
        encoding="utf-8",
    )

    LOGGER.info("Module 13 complete")


if __name__ == "__main__":
    main()
