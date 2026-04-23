from __future__ import annotations

import json
import logging
import random
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List
from uuid import UUID, uuid4

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pydantic import BaseModel, Field
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from utils.preprocessing import UCI_FEATURES  # noqa: E402

RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)
random.seed(RANDOM_STATE)

PLOT_DIR = Path(__file__).resolve().parent / "plots"
REPORT_PATH = ROOT / "reports" / "module_03_digital_twin.txt"
REGISTRY_PATH = Path(__file__).resolve().parent / "twin_registry.json"
MODEL_DIR = ROOT / "saved_models"

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
LOGGER = logging.getLogger(__name__)


class RiskSnapshot(BaseModel):
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    risk_score: float
    risk_label: str
    top_shap_features: List[str] = Field(default_factory=list)


class PatientTwin(BaseModel):
    patient_id: UUID = Field(default_factory=uuid4)

    # Clinical features.
    age: float
    sex: int
    cp: int
    trestbps: float
    chol: float
    fbs: int
    restecg: int
    thalach: float
    exang: int
    oldpeak: float
    slope: int
    ca: int
    thal: int

    # Lifestyle / biometric features.
    height_cm: float = 170.0
    weight_kg: float = 70.0
    bmi: float = 24.0
    smoking: int = 0
    alcohol_intake: int = 0
    physical_activity: int = 1

    # Metadata.
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    risk_history: List[RiskSnapshot] = Field(default_factory=list)

    def update_parameters(self, updates: Dict) -> None:
        for key, value in updates.items():
            if hasattr(self, key):
                setattr(self, key, value)
        self.updated_at = datetime.now(timezone.utc)

    def add_risk_snapshot(self, snapshot: RiskSnapshot) -> None:
        self.risk_history.append(snapshot)
        self.updated_at = datetime.now(timezone.utc)

    def get_trend(self) -> Dict:
        if len(self.risk_history) < 2:
            return {"direction": "stable", "delta": 0.0}
        delta = self.risk_history[-1].risk_score - self.risk_history[0].risk_score
        direction = "increasing" if delta > 0.02 else "decreasing" if delta < -0.02 else "stable"
        return {"direction": direction, "delta": float(delta)}

    def to_json(self) -> str:
        return self.model_dump_json(indent=2)

    @classmethod
    def from_json(cls, payload: str) -> "PatientTwin":
        return cls.model_validate_json(payload)

    def clinical_vector(self) -> np.ndarray:
        return np.array([getattr(self, f) for f in UCI_FEATURES], dtype=float)


class TwinRegistry:
    def __init__(self, path: Path):
        self.path = path
        self.twins: Dict[str, PatientTwin] = {}
        self.load()

    def add(self, twin: PatientTwin) -> None:
        self.twins[str(twin.patient_id)] = twin
        self.save()

    def get(self, patient_id: str) -> PatientTwin | None:
        return self.twins.get(patient_id)

    def save(self) -> None:
        payload = {pid: twin.model_dump(mode="json") for pid, twin in self.twins.items()}
        self.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def load(self) -> None:
        if not self.path.exists():
            return
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.twins = {pid: PatientTwin.model_validate(v) for pid, v in data.items()}


def risk_label(score: float) -> str:
    if score < 0.3:
        return "low"
    if score < 0.7:
        return "medium"
    return "high"


def make_demo_twins() -> List[PatientTwin]:
    return [
        PatientTwin(
            age=38,
            sex=0,
            cp=0,
            trestbps=118,
            chol=185,
            fbs=0,
            restecg=1,
            thalach=172,
            exang=0,
            oldpeak=0.3,
            slope=2,
            ca=0,
            thal=1,
            height_cm=162,
            weight_kg=58,
            bmi=22.1,
            smoking=0,
            alcohol_intake=0,
            physical_activity=1,
        ),
        PatientTwin(
            age=55,
            sex=1,
            cp=1,
            trestbps=140,
            chol=242,
            fbs=1,
            restecg=1,
            thalach=145,
            exang=1,
            oldpeak=1.5,
            slope=1,
            ca=1,
            thal=2,
            height_cm=175,
            weight_kg=86,
            bmi=28.1,
            smoking=1,
            alcohol_intake=1,
            physical_activity=0,
        ),
        PatientTwin(
            age=67,
            sex=1,
            cp=2,
            trestbps=162,
            chol=298,
            fbs=1,
            restecg=0,
            thalach=120,
            exang=1,
            oldpeak=2.6,
            slope=0,
            ca=2,
            thal=3,
            height_cm=170,
            weight_kg=95,
            bmi=32.9,
            smoking=1,
            alcohol_intake=1,
            physical_activity=0,
        ),
    ]


def top_feature_drivers(xgb_model, vector: np.ndarray) -> List[str]:
    importances = xgb_model.feature_importances_
    scores = np.abs(importances * vector)
    ranked = sorted(zip(UCI_FEATURES, scores), key=lambda x: x[1], reverse=True)
    return [name for name, _ in ranked[:5]]


def plot_timeline(twins: List[PatientTwin]) -> None:
    for twin in twins:
        if not twin.risk_history:
            continue
        x = [s.timestamp for s in twin.risk_history]
        y = [s.risk_score for s in twin.risk_history]
        plt.figure(figsize=(10, 6), dpi=300)
        plt.plot(x, y, marker="o")
        plt.title(f"Risk Timeline - {twin.patient_id}")
        plt.xlabel("Timestamp")
        plt.ylabel("Risk Score")
        plt.xticks(rotation=30)
        plt.tight_layout()
        plt.savefig(PLOT_DIR / f"timeline_{twin.patient_id}.png", dpi=300)
        plt.close()


def plot_radar(twins: List[PatientTwin]) -> None:
    radar_features = ["age", "trestbps", "chol", "thalach", "oldpeak", "bmi"]
    labels = radar_features
    n = len(labels)
    angles = np.linspace(0, 2 * np.pi, n, endpoint=False)
    angles = np.concatenate([angles, [angles[0]]])

    plt.figure(figsize=(10, 6), dpi=300)
    ax = plt.subplot(111, polar=True)

    for twin in twins:
        vals = [float(getattr(twin, f)) for f in radar_features]
        vals = np.array(vals)
        norm_vals = (vals - vals.min()) / (vals.max() - vals.min() + 1e-8)
        norm_vals = np.concatenate([norm_vals, [norm_vals[0]]])
        ax.plot(angles, norm_vals, linewidth=2, label=str(twin.patient_id)[:8])
        ax.fill(angles, norm_vals, alpha=0.1)

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(labels)
    ax.set_title("Digital Twin Feature Radar Comparison")
    ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1))
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "twins_radar_chart.png", dpi=300)
    plt.close()


def main() -> None:
    PLOT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    stack_path = MODEL_DIR / "stacking_model.pkl"
    xgb_path = MODEL_DIR / "xgboost_model.pkl"
    prep_path = MODEL_DIR / "module01_preprocessor.joblib"

    if not (stack_path.exists() and xgb_path.exists() and prep_path.exists()):
        raise FileNotFoundError("Module 1 models not found. Run Module 1 first.")

    stacking_model = joblib.load(stack_path)
    preprocessor = joblib.load(prep_path)
    with open(xgb_path, "rb") as f:
        xgb_model = __import__("pickle").load(f)

    registry = TwinRegistry(REGISTRY_PATH)
    twins = make_demo_twins()

    for twin in tqdm(twins, desc="Simulating twins"):
        for step in range(3):
            jitter = {
                "trestbps": float(twin.trestbps + np.random.normal(0, 1.8)),
                "chol": float(twin.chol + np.random.normal(0, 4.5)),
                "bmi": float(max(16.0, twin.bmi + np.random.normal(0, 0.25))),
            }
            twin.update_parameters(jitter)
            vec = twin.clinical_vector().reshape(1, -1)
            vec_scaled = preprocessor.transform(vec)
            risk = float(stacking_model.predict_proba(vec_scaled)[0, 1])
            top = top_feature_drivers(xgb_model, vec_scaled.flatten())
            twin.add_risk_snapshot(
                RiskSnapshot(
                    risk_score=risk,
                    risk_label=risk_label(risk),
                    top_shap_features=top,
                )
            )
        registry.add(twin)

    plot_timeline(twins)
    plot_radar(twins)

    lines = ["=== MODULE 03: DIGITAL TWIN SYSTEM ==="]
    lines.append("\n=== SCHEMA DOCUMENTATION ===")
    schema = PatientTwin.model_json_schema()
    lines.append(json.dumps(schema, indent=2))

    lines.append("\n=== DEMO OUTPUT (3 TWINS) ===")
    for twin in twins:
        lines.append(f"\nTwin ID: {twin.patient_id}")
        lines.append(f"Trend: {twin.get_trend()}")
        for snap in twin.risk_history:
            lines.append(
                f"- {snap.timestamp.isoformat()} | risk={snap.risk_score:.4f} | label={snap.risk_label} | top={snap.top_shap_features}"
            )

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    LOGGER.info("Module 03 complete")


if __name__ == "__main__":
    main()
