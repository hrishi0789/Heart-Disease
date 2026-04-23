from __future__ import annotations

import logging
import pickle
import random
import sys
from pathlib import Path
from typing import List, Tuple

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.model_selection import train_test_split
from tqdm import tqdm
from xgboost import XGBRegressor

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from utils.data_loader import load_framingham  # noqa: E402
from utils.preprocessing import map_framingham_to_uci  # noqa: E402

RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)
random.seed(RANDOM_STATE)
torch.manual_seed(RANDOM_STATE)

MODEL_DIR = ROOT / "saved_models"
REPORT_PATH = ROOT / "reports" / "module_04_time_simulation.txt"
PLOT_DIR = Path(__file__).resolve().parent / "plots"

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
LOGGER = logging.getLogger(__name__)


class RiskLSTM(nn.Module):
    def __init__(self, input_size: int, hidden_size: int = 64, num_layers: int = 2):
        super().__init__()
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=0.2,
        )
        self.head = nn.Sequential(
            nn.Linear(hidden_size, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
        )

    def forward(self, x):
        out, _ = self.lstm(x)
        last = out[:, -1, :]
        return self.head(last)


def evolve_framingham_state(row: pd.Series) -> pd.Series:
    n = row.copy()
    n["totChol"] = max(120.0, row["totChol"] + np.random.normal(0, 3) + (1.2 if row["currentSmoker"] else 0.2))
    n["sysBP"] = max(85.0, row["sysBP"] + np.random.normal(0, 2.0) + (0.8 if row["prevalentHyp"] else 0.1))
    n["diaBP"] = max(55.0, row["diaBP"] + np.random.normal(0, 1.5) + (0.5 if row["prevalentHyp"] else 0.05))
    n["BMI"] = max(15.0, row["BMI"] + np.random.normal(0, 0.2) + (0.08 if row["currentSmoker"] == 0 else 0.0))
    n["heartRate"] = max(45.0, row["heartRate"] + np.random.normal(0, 1.0))
    n["glucose"] = max(55.0, row["glucose"] + np.random.normal(0, 1.8) + (0.5 if row["diabetes"] else 0.1))
    return n


def predict_risk(xgb_clf, preprocessor, fr_df: pd.DataFrame) -> np.ndarray:
    mapped, _ = map_framingham_to_uci(fr_df)
    mapped_arr = preprocessor.transform(mapped)
    return xgb_clf.predict_proba(mapped_arr)[:, 1]


def build_synthetic_trajectories(
    framingham: pd.DataFrame,
    xgb_clf,
    preprocessor,
    n_patients: int = 1200,
    time_steps: int = 10,
) -> Tuple[pd.DataFrame, np.ndarray, np.ndarray, List[np.ndarray], List[np.ndarray]]:
    cols = framingham.columns.tolist()
    sample = framingham.sample(n=min(n_patients, len(framingham)), random_state=RANDOM_STATE).reset_index(drop=True)

    xgb_rows = []
    xgb_targets = []
    seq_X = []
    seq_y = []
    all_trajectories = []
    all_risks = []

    for _, base in tqdm(sample.iterrows(), total=len(sample), desc="Generating trajectories"):
        states = [base.copy()]
        for _ in range(time_steps - 1):
            states.append(evolve_framingham_state(states[-1]))
        state_df = pd.DataFrame(states)[cols]
        risks = predict_risk(xgb_clf, preprocessor, state_df)

        all_trajectories.append(state_df.values)
        all_risks.append(risks)

        for t in range(time_steps - 1):
            xgb_rows.append(state_df.iloc[t].values)
            xgb_targets.append(risks[t + 1])

        seq_len = 5
        for t in range(time_steps - seq_len):
            seq_X.append(state_df.iloc[t : t + seq_len].values)
            seq_y.append(risks[t + seq_len])

    return (
        pd.DataFrame(xgb_rows, columns=cols),
        np.array(xgb_targets, dtype=float),
        np.array(seq_X, dtype=float),
        np.array(seq_y, dtype=float),
        all_trajectories,
        all_risks,
    )


def train_lstm(
    X_seq_train: np.ndarray,
    y_seq_train: np.ndarray,
    X_seq_val: np.ndarray,
    y_seq_val: np.ndarray,
    device: torch.device,
    epochs: int = 30,
) -> Tuple[RiskLSTM, List[float]]:
    model = RiskLSTM(input_size=X_seq_train.shape[-1]).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    criterion = nn.MSELoss()

    x_train_t = torch.tensor(X_seq_train, dtype=torch.float32, device=device)
    y_train_t = torch.tensor(y_seq_train, dtype=torch.float32, device=device).unsqueeze(1)
    x_val_t = torch.tensor(X_seq_val, dtype=torch.float32, device=device)
    y_val_t = torch.tensor(y_seq_val, dtype=torch.float32, device=device).unsqueeze(1)

    losses = []
    for _ in tqdm(range(epochs), desc="LSTM training"):
        model.train()
        optimizer.zero_grad()
        pred = model(x_train_t)
        loss = criterion(pred, y_train_t)
        loss.backward()
        optimizer.step()

        model.eval()
        with torch.no_grad():
            val_loss = criterion(model(x_val_t), y_val_t).item()
        losses.append(val_loss)

    return model, losses


def main() -> None:
    PLOT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    xgb_path = MODEL_DIR / "xgboost_model.pkl"
    prep_path = MODEL_DIR / "module01_preprocessor.joblib"
    if not (xgb_path.exists() and prep_path.exists()):
        raise FileNotFoundError("Module 1 artifacts are missing. Run Module 1 first.")

    with open(xgb_path, "rb") as f:
        xgb_clf = pickle.load(f)
    preprocessor = joblib.load(prep_path)

    framingham = load_framingham()

    X_reg, y_reg, X_seq, y_seq, trajectories, trajectory_risks = build_synthetic_trajectories(
        framingham,
        xgb_clf,
        preprocessor,
        n_patients=1200,
        time_steps=10,
    )

    X_train, X_test, y_train, y_test = train_test_split(
        X_reg,
        y_reg,
        test_size=0.2,
        random_state=RANDOM_STATE,
    )

    use_cuda = torch.cuda.is_available()
    xgb_params = {
        "n_estimators": 600,
        "learning_rate": 0.03,
        "max_depth": 6,
        "subsample": 0.9,
        "colsample_bytree": 0.9,
        "objective": "reg:squarederror",
        "random_state": RANDOM_STATE,
        "n_jobs": -1,
    }
    if use_cuda:
        xgb_params.update({"tree_method": "hist", "device": "cuda"})

    try:
        reg = XGBRegressor(**xgb_params)
        reg.fit(X_train, y_train)
    except Exception:
        xgb_params.pop("device", None)
        reg = XGBRegressor(**xgb_params)
        reg.fit(X_train, y_train)

    pred_xgb = reg.predict(X_test)
    rmse_xgb = float(np.sqrt(mean_squared_error(y_test, pred_xgb)))
    mae_xgb = float(mean_absolute_error(y_test, pred_xgb))

    Xs_train, Xs_test, ys_train, ys_test = train_test_split(
        X_seq,
        y_seq,
        test_size=0.2,
        random_state=RANDOM_STATE,
    )

    device = torch.device("cuda" if use_cuda else "cpu")
    lstm_model, loss_curve = train_lstm(Xs_train, ys_train, Xs_test, ys_test, device=device, epochs=30)

    with torch.no_grad():
        pred_lstm = (
            lstm_model(torch.tensor(Xs_test, dtype=torch.float32, device=device))
            .squeeze(1)
            .detach()
            .cpu()
            .numpy()
        )

    rmse_lstm = float(np.sqrt(mean_squared_error(ys_test, pred_lstm)))
    mae_lstm = float(mean_absolute_error(ys_test, pred_lstm))

    with open(MODEL_DIR / "time_xgb_regressor.pkl", "wb") as f:
        pickle.dump(reg, f)
    torch.save(lstm_model.state_dict(), MODEL_DIR / "time_lstm.pt")

    plt.figure(figsize=(10, 6), dpi=300)
    plt.scatter(y_test, pred_xgb, alpha=0.5, label="XGBoost Regressor")
    plt.scatter(ys_test, pred_lstm, alpha=0.5, label="LSTM")
    mx = max(float(np.max(y_test)), float(np.max(ys_test)))
    mn = min(float(np.min(y_test)), float(np.min(ys_test)))
    plt.plot([mn, mx], [mn, mx], "k--")
    plt.xlabel("Actual Risk")
    plt.ylabel("Predicted Risk")
    plt.title("Predicted vs Actual Risk Score")
    plt.legend()
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "predicted_vs_actual_risk.png", dpi=300)
    plt.close()

    plt.figure(figsize=(10, 6), dpi=300)
    for i in range(min(5, len(trajectory_risks))):
        plt.plot(range(10), trajectory_risks[i], marker="o", label=f"Patient {i+1}")
    plt.xlabel("Time Step")
    plt.ylabel("Risk Score")
    plt.title("Risk Trajectories for Sample Patients")
    plt.legend()
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "risk_trajectory_5_patients.png", dpi=300)
    plt.close()

    imp = reg.feature_importances_
    ranked = sorted(zip(X_reg.columns.tolist(), imp), key=lambda x: x[1], reverse=True)[:15]
    plt.figure(figsize=(10, 6), dpi=300)
    plt.barh([k for k, _ in ranked][::-1], [v for _, v in ranked][::-1])
    plt.xlabel("Importance")
    plt.ylabel("Feature")
    plt.title("XGBoost Regressor Feature Importance")
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "xgb_regressor_feature_importance.png", dpi=300)
    plt.close()

    plt.figure(figsize=(10, 6), dpi=300)
    plt.plot(loss_curve, label="Validation Loss")
    plt.xlabel("Epoch")
    plt.ylabel("MSE Loss")
    plt.title("LSTM Training Loss Curve")
    plt.legend()
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "lstm_training_loss_curve.png", dpi=300)
    plt.close()

    lines = ["=== MODULE 04: TIME-BASED HEALTH SIMULATION ==="]
    lines.append("\n=== MODEL PERFORMANCE ===")
    lines.append(f"XGBoost Regressor RMSE: {rmse_xgb:.6f}")
    lines.append(f"XGBoost Regressor MAE: {mae_xgb:.6f}")
    lines.append(f"LSTM RMSE: {rmse_lstm:.6f}")
    lines.append(f"LSTM MAE: {mae_lstm:.6f}")

    lines.append("\n=== XGBOOST FEATURE IMPORTANCE (TOP 15) ===")
    for feat, val in ranked:
        lines.append(f"- {feat}: {float(val):.6f}")

    lines.append("\n=== SYNTHETIC TIME-SERIES METHODOLOGY ===")
    lines.append(
        "For each sampled Framingham patient, a 10-step synthetic trajectory was generated using Gaussian perturbations plus trend drifts."
    )
    lines.append(
        "Smoker trajectories included gradual total cholesterol increase; prevalent hypertension added upward drift in systolic and diastolic BP."
    )
    lines.append(
        "At each step, risk score was generated by applying Module 1 XGBoost risk model on mapped UCI-equivalent features."
    )

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    LOGGER.info("Module 04 complete")


if __name__ == "__main__":
    main()
