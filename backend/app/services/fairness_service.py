from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path


def _fairness_csv_path() -> Path:
    return Path(__file__).resolve().parents[3] / "ml" / "modules" / "15_fairness" / "fairness_report.csv"


def get_fairness_report() -> dict:
    p = _fairness_csv_path()
    if not p.exists():
        return {
            "demographic_parity_difference": 0.0,
            "equalized_odds_difference": 0.0,
            "group_metrics": [],
            "flagged_groups": [],
            "last_computed": datetime.now(timezone.utc),
        }

    with p.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    metrics = []
    flagged = []
    for row in rows:
        rec = {
            "group": row.get("group", ""),
            "sensitive_feature": row.get("group_type", ""),
            "accuracy": float(row.get("accuracy", 0.0)),
            "precision": float(row.get("precision", 0.0)),
            "recall": float(row.get("recall", 0.0)),
            "f1": float(row.get("f1", 0.0)),
            "fpr": float(row.get("fpr", 0.0)),
            "fnr": float(row.get("fnr", 0.0)),
        }
        metrics.append(rec)
        if rec["recall"] < 0.70:
            flagged.append({"group": rec["group"], "metric": "recall", "value": rec["recall"], "threshold": 0.70})

    dp = 0.0
    eo = 0.0
    if metrics:
        recalls = [m["recall"] for m in metrics]
        fprs = [m["fpr"] for m in metrics]
        fnrs = [m["fnr"] for m in metrics]
        dp = max(recalls) - min(recalls)
        eo = max(max(fprs) - min(fprs), max(fnrs) - min(fnrs))

    return {
        "demographic_parity_difference": float(dp),
        "equalized_odds_difference": float(eo),
        "group_metrics": metrics,
        "flagged_groups": flagged,
        "last_computed": datetime.now(timezone.utc),
    }
