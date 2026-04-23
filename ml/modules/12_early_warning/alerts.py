from __future__ import annotations

import json
import logging
import random
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from utils.data_loader import load_framingham  # noqa: E402

RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)
random.seed(RANDOM_STATE)

REPORT_PATH = ROOT / "reports" / "module_12_early_warning.txt"
PLOT_DIR = Path(__file__).resolve().parent / "plots"
THRESHOLD_PATH = Path(__file__).resolve().parent / "alert_thresholds.json"

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
LOGGER = logging.getLogger(__name__)


@dataclass
class RiskSnapshot:
    timestamp: datetime
    risk_score: float
    risk_label: str
    top_shap_features: List[str]


@dataclass
class PatientTwin:
    patient_id: str
    sysBP: float
    totChol: float
    BMI: float
    heartRate: float
    glucose: float


@dataclass
class Alert:
    feature: str
    current_value: float
    z_score: float
    threshold: str
    severity: str
    suggestion: str


class AlertEngine:
    def __init__(self, thresholds: dict):
        self.thresholds = thresholds

    def _severity(self, z: float) -> str | None:
        az = abs(z)
        if az > 3:
            return "high"
        if az > 2:
            return "medium"
        return None

    def check_patient(self, twin: PatientTwin, history: List[RiskSnapshot]) -> List[Alert]:
        alerts = []
        suggestions = {
            "sysBP": "Schedule blood pressure review and medication adherence check.",
            "totChol": "Consult dietitian and review lipid management plan.",
            "BMI": "Initiate structured weight-reduction intervention.",
            "heartRate": "Evaluate stress, hydration, and arrhythmia risk.",
            "glucose": "Perform fasting glucose/HbA1c follow-up.",
        }

        for feature in ["sysBP", "totChol", "BMI", "heartRate", "glucose"]:
            val = float(getattr(twin, feature))
            t = self.thresholds[feature]
            z = (val - t["mean"]) / (t["std"] + 1e-8)
            sev = self._severity(z)
            if sev:
                bound = "3sigma" if abs(z) > 3 else "2sigma"
                alerts.append(
                    Alert(
                        feature=feature,
                        current_value=val,
                        z_score=float(z),
                        threshold=bound,
                        severity=sev,
                        suggestion=suggestions[feature],
                    )
                )

        if history:
            if history[-1].risk_score > 0.75:
                alerts.append(
                    Alert(
                        feature="risk_score",
                        current_value=history[-1].risk_score,
                        z_score=0.0,
                        threshold="clinical",
                        severity="high",
                        suggestion="Escalate to cardiology risk pathway due to persistent high predicted risk.",
                    )
                )

        return alerts


def compute_thresholds(df: pd.DataFrame) -> dict:
    thresholds = {}
    for c in ["sysBP", "totChol", "BMI", "heartRate", "glucose"]:
        mean = float(df[c].mean())
        std = float(df[c].std(ddof=0))
        thresholds[c] = {
            "mean": mean,
            "std": std,
            "lower_2sigma": mean - 2 * std,
            "upper_2sigma": mean + 2 * std,
            "lower_3sigma": mean - 3 * std,
            "upper_3sigma": mean + 3 * std,
        }
    return thresholds


def rolling_zscores(series: pd.Series, window: int = 3) -> pd.Series:
    rmean = series.rolling(window=window, min_periods=2).mean()
    rstd = series.rolling(window=window, min_periods=2).std(ddof=0)
    return (series - rmean) / (rstd + 1e-8)


def main() -> None:
    PLOT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    df = load_framingham()
    thresholds = compute_thresholds(df)
    THRESHOLD_PATH.write_text(json.dumps(thresholds, indent=2), encoding="utf-8")

    # Distribution plots with threshold lines.
    for feature in tqdm(["sysBP", "totChol", "BMI", "heartRate", "glucose"], desc="Plotting thresholds"):
        t = thresholds[feature]
        plt.figure(figsize=(10, 6), dpi=300)
        sns.histplot(df[feature], kde=True)
        plt.axvline(t["upper_2sigma"], color="orange", linestyle="--", label="+2sigma")
        plt.axvline(t["upper_3sigma"], color="red", linestyle="--", label="+3sigma")
        plt.axvline(t["lower_2sigma"], color="orange", linestyle="--", label="-2sigma")
        plt.axvline(t["lower_3sigma"], color="red", linestyle="--", label="-3sigma")
        plt.title(f"{feature} Distribution with Alert Thresholds")
        plt.xlabel(feature)
        plt.ylabel("Count")
        plt.legend()
        plt.tight_layout()
        plt.savefig(PLOT_DIR / f"distribution_{feature}.png", dpi=300)
        plt.close()

    # Demo patient progression.
    twin = PatientTwin(
        patient_id="demo_worsening_bp",
        sysBP=128,
        totChol=205,
        BMI=27,
        heartRate=78,
        glucose=96,
    )

    history = []
    timeline_alerts = []
    time_points = []
    bp_values = []

    engine = AlertEngine(thresholds)

    for step in range(5):
        t = datetime.now(timezone.utc) + timedelta(days=step * 30)
        twin.sysBP += 6 + np.random.normal(0, 0.8)
        twin.totChol += 2 + np.random.normal(0, 0.5)
        twin.BMI += 0.2
        risk = min(0.95, 0.35 + 0.12 * step)
        snap = RiskSnapshot(timestamp=t, risk_score=risk, risk_label="high" if risk > 0.7 else "medium", top_shap_features=["trestbps", "chol", "age"])
        history.append(snap)

        alerts = engine.check_patient(twin, history)
        timeline_alerts.append({"step": step + 1, "timestamp": t, "sysBP": twin.sysBP, "alerts": alerts})
        time_points.append(t)
        bp_values.append(twin.sysBP)

    # Rolling z-score demonstration for systolic BP.
    z = rolling_zscores(pd.Series(bp_values), window=3)

    plt.figure(figsize=(10, 6), dpi=300)
    plt.plot(time_points, bp_values, marker="o", label="sysBP")
    for i, row in enumerate(timeline_alerts):
        if row["alerts"]:
            plt.scatter(row["timestamp"], row["sysBP"], color="red", s=80)
            plt.annotate(f"{len(row['alerts'])} alert(s)", (row["timestamp"], row["sysBP"]), textcoords="offset points", xytext=(0, 8), ha="center")
    plt.title("Alert Timeline: Worsening Blood Pressure")
    plt.xlabel("Time")
    plt.ylabel("sysBP")
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "alert_timeline_demo.png", dpi=300)
    plt.close()

    lines = ["=== MODULE 12: EARLY WARNING & ALERT SYSTEM ==="]
    lines.append("\n=== THRESHOLD TABLE ===")
    lines.append(pd.DataFrame(thresholds).T.to_string())

    lines.append("\n=== DEMO ALERT LOG ===")
    for row in timeline_alerts:
        lines.append(f"\nStep {row['step']} | {row['timestamp'].isoformat()} | sysBP={row['sysBP']:.2f}")
        if not row["alerts"]:
            lines.append("- No alerts")
        else:
            for alert in row["alerts"]:
                lines.append(
                    f"- feature={alert.feature}, value={alert.current_value:.3f}, z={alert.z_score:.3f}, threshold={alert.threshold}, severity={alert.severity}, suggestion={alert.suggestion}"
                )

    lines.append("\n=== ROLLING Z-SCORE (sysBP, window=3) ===")
    lines.append(pd.Series(z).to_string(index=True))

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    LOGGER.info("Module 12 complete")


if __name__ == "__main__":
    main()
