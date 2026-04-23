from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import pandas as pd
from tqdm import tqdm

ROOT = Path(__file__).resolve().parent

MODULE_SCRIPTS = [
    ("01_risk_prediction", ROOT / "modules" / "01_risk_prediction" / "train.py"),
    ("02_explainability", ROOT / "modules" / "02_explainability" / "explain.py"),
    ("03_digital_twin", ROOT / "modules" / "03_digital_twin" / "twin.py"),
    ("04_time_simulation", ROOT / "modules" / "04_time_simulation" / "simulate.py"),
    ("05_scenario_engine", ROOT / "modules" / "05_scenario_engine" / "scenario.py"),
    ("06_rl_planner", ROOT / "modules" / "06_rl_planner" / "rl_train.py"),
    ("07_calibration", ROOT / "modules" / "07_calibration" / "calibrate.py"),
    ("08_causal_modeling", ROOT / "modules" / "08_causal_modeling" / "causal.py"),
    ("12_early_warning", ROOT / "modules" / "12_early_warning" / "alerts.py"),
    ("13_recommendations", ROOT / "modules" / "13_recommendations" / "recommend.py"),
    ("15_fairness", ROOT / "modules" / "15_fairness" / "fairness.py"),
]


def run_script(script_path: Path) -> tuple[bool, str]:
    proc = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    success = proc.returncode == 0
    output = (proc.stdout or "") + "\n" + (proc.stderr or "")
    return success, output.strip()


def main() -> None:
    results = []

    for module_name, script in tqdm(MODULE_SCRIPTS, desc="Running ML modules"):
        t0 = time.time()
        if not script.exists():
            results.append(
                {
                    "module": module_name,
                    "status": "✗",
                    "time_sec": 0.0,
                    "message": f"Script not found: {script}",
                }
            )
            continue

        try:
            ok, out = run_script(script)
            results.append(
                {
                    "module": module_name,
                    "status": "✓" if ok else "✗",
                    "time_sec": round(time.time() - t0, 2),
                    "message": out[-500:] if out else "",
                }
            )
        except Exception as exc:
            results.append(
                {
                    "module": module_name,
                    "status": "✗",
                    "time_sec": round(time.time() - t0, 2),
                    "message": str(exc),
                }
            )

    summary_df = pd.DataFrame(results)
    print("\n=== PIPELINE SUMMARY ===")
    print(summary_df[["module", "status", "time_sec"]].to_string(index=False))

    log_path = ROOT / "reports" / "run_all_summary.txt"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(summary_df.to_string(index=False), encoding="utf-8")
    print(f"\nDetailed summary saved to: {log_path}")


if __name__ == "__main__":
    main()
