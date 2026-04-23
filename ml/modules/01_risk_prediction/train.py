from __future__ import annotations

import json
import logging
import pickle
import random
import sys
import time
from pathlib import Path
from typing import Dict, List

import joblib
import lightgbm as lgb
import matplotlib.pyplot as plt
import numpy as np
import optuna
import pandas as pd
import seaborn as sns
from catboost import CatBoostClassifier
from sklearn.ensemble import StackingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    auc,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from tqdm import tqdm
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from utils.data_loader import load_cardio_train, load_uci_combined  # noqa: E402
from utils.preprocessing import UCI_FEATURES  # noqa: E402

RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)
random.seed(RANDOM_STATE)

MODEL_DIR = ROOT / "saved_models"
REPORT_DIR = ROOT / "reports"
PLOT_DIR = Path(__file__).resolve().parent / "plots"

LOGGER = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")


def gpu_available() -> bool:
    try:
        import torch

        return torch.cuda.is_available()
    except Exception:
        return False


def make_preprocess_pipeline():
    return Pipeline([("imputer", SimpleImputer(strategy="median"))])


def suggest_xgb_params(trial: optuna.Trial, use_gpu: bool) -> Dict:
    params = {
        "n_estimators": trial.suggest_int("n_estimators", 200, 500),
        "max_depth": trial.suggest_int("max_depth", 2, 6),
        "learning_rate": trial.suggest_float("learning_rate", 0.015, 0.12, log=True),
        "subsample": trial.suggest_float("subsample", 0.7, 0.95),
        "colsample_bytree": trial.suggest_float("colsample_bytree", 0.7, 0.95),
        "reg_alpha": trial.suggest_float("reg_alpha", 1e-2, 20.0, log=True),
        "reg_lambda": trial.suggest_float("reg_lambda", 1e-2, 20.0, log=True),
        "min_child_weight": trial.suggest_int("min_child_weight", 3, 20),
        "gamma": trial.suggest_float("gamma", 0.0, 3.0),
        "objective": "binary:logistic",
        "eval_metric": "logloss",
        "random_state": RANDOM_STATE,
        "n_jobs": -1,
    }
    if use_gpu:
        params.update({"tree_method": "hist", "device": "cuda"})
    else:
        params.update({"tree_method": "hist"})
    return params


def suggest_cat_params(trial: optuna.Trial, use_gpu: bool) -> Dict:
    params = {
        "iterations": trial.suggest_int("iterations", 250, 650),
        "depth": trial.suggest_int("depth", 4, 7),
        "learning_rate": trial.suggest_float("learning_rate", 0.015, 0.12, log=True),
        "l2_leaf_reg": trial.suggest_float("l2_leaf_reg", 1e-2, 25.0, log=True),
        "random_strength": trial.suggest_float("random_strength", 0.5, 3.0),
        "bagging_temperature": trial.suggest_float("bagging_temperature", 0.0, 2.0),
        "loss_function": "Logloss",
        "eval_metric": "AUC",
        "random_seed": RANDOM_STATE,
        "verbose": 0,
    }
    if use_gpu:
        params.update({"task_type": "GPU", "devices": "0"})
    else:
        params.update({"task_type": "CPU"})
    return params


def tune_xgboost(X: pd.DataFrame, y: pd.Series, use_gpu: bool, n_trials: int = 50) -> Dict:
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)

    def objective(trial: optuna.Trial) -> float:
        params = suggest_xgb_params(trial, use_gpu=use_gpu)
        model = XGBClassifier(**params)
        val_scores = []
        train_scores = []
        for train_idx, val_idx in cv.split(X, y):
            X_train, X_val = X.iloc[train_idx], X.iloc[val_idx]
            y_train, y_val = y.iloc[train_idx], y.iloc[val_idx]
            model.fit(
                X_train,
                y_train,
                eval_set=[(X_val, y_val)],
                verbose=False,
            )
            y_train_prob = model.predict_proba(X_train)[:, 1]
            y_prob = model.predict_proba(X_val)[:, 1]
            train_scores.append(roc_auc_score(y_train, y_train_prob))
            val_scores.append(roc_auc_score(y_val, y_prob))

        mean_val = float(np.mean(val_scores))
        mean_train = float(np.mean(train_scores))
        overfit_penalty = max(0.0, mean_train - mean_val)
        return mean_val - 0.45 * overfit_penalty

    study = optuna.create_study(direction="maximize")
    study.optimize(objective, n_trials=n_trials, show_progress_bar=False)
    return study.best_params


def tune_catboost(X: pd.DataFrame, y: pd.Series, use_gpu: bool, n_trials: int = 50) -> Dict:
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)

    def objective(trial: optuna.Trial) -> float:
        params = suggest_cat_params(trial, use_gpu=use_gpu)
        model = CatBoostClassifier(**params)
        val_scores = []
        train_scores = []
        for train_idx, val_idx in cv.split(X, y):
            X_train, X_val = X.iloc[train_idx], X.iloc[val_idx]
            y_train, y_val = y.iloc[train_idx], y.iloc[val_idx]
            model.fit(X_train, y_train, eval_set=(X_val, y_val), verbose=0)
            y_train_prob = model.predict_proba(X_train)[:, 1]
            y_prob = model.predict_proba(X_val)[:, 1]
            train_scores.append(roc_auc_score(y_train, y_train_prob))
            val_scores.append(roc_auc_score(y_val, y_prob))

        mean_val = float(np.mean(val_scores))
        mean_train = float(np.mean(train_scores))
        overfit_penalty = max(0.0, mean_train - mean_val)
        return mean_val - 0.45 * overfit_penalty

    study = optuna.create_study(direction="maximize")
    study.optimize(objective, n_trials=n_trials, show_progress_bar=False)
    return study.best_params


def compute_metrics(model, X_test: pd.DataFrame, y_test: pd.Series) -> Dict[str, float | str | np.ndarray]:
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]
    p, r, _ = precision_recall_curve(y_test, y_prob)
    return {
        "accuracy": float(accuracy_score(y_test, y_pred)),
        "precision": float(precision_score(y_test, y_pred, zero_division=0)),
        "recall": float(recall_score(y_test, y_pred, zero_division=0)),
        "f1": float(f1_score(y_test, y_pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_test, y_prob)),
        "pr_auc": float(auc(r, p)),
        "classification_report": classification_report(y_test, y_pred, zero_division=0),
        "y_pred": y_pred,
        "y_prob": y_prob,
    }


def run_cross_validation(models: Dict[str, object], X: pd.DataFrame, y: pd.Series) -> Dict[str, Dict]:
    scoring = {
        "accuracy": "accuracy",
        "precision": "precision",
        "recall": "recall",
        "f1": "f1",
        "roc_auc": "roc_auc",
        "pr_auc": "average_precision",
    }
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    out = {}
    for name in tqdm(models.keys(), desc="Cross-validating models"):
        cv_result = cross_validate(models[name], X, y, cv=cv, scoring=scoring, n_jobs=-1)
        out[name] = {
            metric: {
                "mean": float(np.mean(values)),
                "std": float(np.std(values)),
                "fold_scores": [float(v) for v in values],
            }
            for metric, values in cv_result.items()
            if metric.startswith("test_")
        }
    return out


def plot_roc_pr(models: Dict[str, object], X_test: pd.DataFrame, y_test: pd.Series) -> None:
    plt.figure(figsize=(10, 6), dpi=300)
    for name, model in models.items():
        prob = model.predict_proba(X_test)[:, 1]
        fpr, tpr, _ = roc_curve(y_test, prob)
        roc_auc = roc_auc_score(y_test, prob)
        plt.plot(fpr, tpr, label=f"{name} AUC={roc_auc:.3f}")
    plt.plot([0, 1], [0, 1], "k--", label="Random")
    plt.xlabel("False Positive Rate")
    plt.ylabel("True Positive Rate")
    plt.title("ROC Curve: All Models")
    plt.legend()
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "roc_all_models.png", dpi=300)
    plt.close()

    plt.figure(figsize=(10, 6), dpi=300)
    for name, model in models.items():
        prob = model.predict_proba(X_test)[:, 1]
        p, r, _ = precision_recall_curve(y_test, prob)
        pr_auc = auc(r, p)
        plt.plot(r, p, label=f"{name} PR-AUC={pr_auc:.3f}")
    plt.xlabel("Recall")
    plt.ylabel("Precision")
    plt.title("Precision-Recall Curve: All Models")
    plt.legend()
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "pr_all_models.png", dpi=300)
    plt.close()


def plot_conf_mats(results: Dict[str, Dict], y_test: pd.Series) -> None:
    for name, metrics in results.items():
        cm = confusion_matrix(y_test, metrics["y_pred"])
        plt.figure(figsize=(10, 6), dpi=300)
        sns.heatmap(cm, annot=True, fmt="d", cmap="Blues")
        plt.title(f"Confusion Matrix - {name}")
        plt.xlabel("Predicted")
        plt.ylabel("True")
        plt.tight_layout()
        plt.savefig(PLOT_DIR / f"confusion_matrix_{name}.png", dpi=300)
        plt.close()


def plot_feature_importances(xgb_model, cat_model, feature_names: List[str]) -> Dict[str, List[tuple[str, float]]]:
    xgb_importance = xgb_model.feature_importances_
    xgb_ranked = sorted(zip(feature_names, xgb_importance), key=lambda x: x[1], reverse=True)

    cat_importance = cat_model.get_feature_importance()
    cat_ranked = sorted(zip(feature_names, cat_importance), key=lambda x: x[1], reverse=True)

    for name, ranked in [("xgboost", xgb_ranked), ("catboost", cat_ranked)]:
        top10 = ranked[:10]
        plt.figure(figsize=(10, 6), dpi=300)
        sns.barplot(x=[v for _, v in top10], y=[k for k, _ in top10], orient="h")
        plt.title(f"Top 10 Feature Importances - {name}")
        plt.xlabel("Importance")
        plt.ylabel("Feature")
        plt.tight_layout()
        plt.savefig(PLOT_DIR / f"feature_importance_{name}.png", dpi=300)
        plt.close()

    return {
        "xgboost": [(k, float(v)) for k, v in xgb_ranked[:10]],
        "catboost": [(k, float(v)) for k, v in cat_ranked[:10]],
    }


def plot_cv_distribution(cv_results: Dict[str, Dict]) -> None:
    rows = []
    for model_name, m in cv_results.items():
        for metric, vals in m.items():
            metric_name = metric.replace("test_", "")
            for score in vals["fold_scores"]:
                rows.append({"model": model_name, "metric": metric_name, "score": score})
    df = pd.DataFrame(rows)

    plt.figure(figsize=(12, 7), dpi=300)
    sns.boxplot(data=df, x="metric", y="score", hue="model")
    plt.title("Cross-Validation Score Distribution")
    plt.xlabel("Metric")
    plt.ylabel("Score")
    plt.xticks(rotation=30)
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "cv_score_distribution_boxplot.png", dpi=300)
    plt.close()


def plot_learning_curves_xgb(X: pd.DataFrame, y: pd.Series, xgb_params: Dict) -> None:
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    train_curves = []
    val_curves = []

    for fold, (train_idx, val_idx) in enumerate(
        tqdm(cv.split(X, y), total=5, desc="Learning curves folds"), start=1
    ):
        X_train, X_val = X.iloc[train_idx], X.iloc[val_idx]
        y_train, y_val = y.iloc[train_idx], y.iloc[val_idx]
        model = XGBClassifier(**xgb_params)
        model.fit(
            X_train,
            y_train,
            eval_set=[(X_train, y_train), (X_val, y_val)],
            verbose=False,
        )
        evals = model.evals_result()
        train_curves.append(evals["validation_0"]["logloss"])
        val_curves.append(evals["validation_1"]["logloss"])

    max_len = max(len(x) for x in train_curves)
    train_arr = np.array([np.pad(x, (0, max_len - len(x)), mode="edge") for x in train_curves])
    val_arr = np.array([np.pad(x, (0, max_len - len(x)), mode="edge") for x in val_curves])

    plt.figure(figsize=(10, 6), dpi=300)
    plt.plot(train_arr.mean(axis=0), label="Train Loss")
    plt.plot(val_arr.mean(axis=0), label="Validation Loss")
    plt.fill_between(
        np.arange(max_len),
        train_arr.mean(axis=0) - train_arr.std(axis=0),
        train_arr.mean(axis=0) + train_arr.std(axis=0),
        alpha=0.2,
    )
    plt.fill_between(
        np.arange(max_len),
        val_arr.mean(axis=0) - val_arr.std(axis=0),
        val_arr.mean(axis=0) + val_arr.std(axis=0),
        alpha=0.2,
    )
    plt.title("Learning Curves (XGBoost, 5-fold)")
    plt.xlabel("Boosting Round")
    plt.ylabel("Log Loss")
    plt.legend()
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "learning_curves.png", dpi=300)
    plt.close()


def write_report(
    model_results: Dict[str, Dict],
    cv_results: Dict[str, Dict],
    external_auc: float,
    feat_imp: Dict[str, List[tuple[str, float]]],
) -> None:
    path = REPORT_DIR / "module_01_risk_prediction.txt"
    lines = []

    lines.append("=== MODULE 01: RISK PREDICTION ENGINE ===")
    lines.append("\n=== HOLDOUT PERFORMANCE ===")
    for model_name, metrics in model_results.items():
        lines.append(f"\n=== {model_name} ===")
        for key in ["accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc"]:
            lines.append(f"{key}: {metrics[key]:.6f}")
        lines.append("\nClassification Report:")
        lines.append(metrics["classification_report"])

    lines.append("\n=== CROSS-VALIDATION (5-FOLD) MEAN +- STD ===")
    for model_name, cvals in cv_results.items():
        lines.append(f"\n=== {model_name} ===")
        for metric, vals in cvals.items():
            metric_name = metric.replace("test_", "")
            lines.append(f"{metric_name}: {vals['mean']:.6f} +- {vals['std']:.6f}")

    lines.append("\n=== CROSS-DATASET VALIDATION (cardio_train) ===")
    lines.append(f"Cross-dataset ROC-AUC: {external_auc:.6f}")

    lines.append("\n=== FEATURE IMPORTANCES (TOP 10) ===")
    for model_name, ranked in feat_imp.items():
        lines.append(f"\n{model_name}:")
        for feat, score in ranked:
            lines.append(f"- {feat}: {score:.6f}")

    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    start = time.time()
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    PLOT_DIR.mkdir(parents=True, exist_ok=True)

    LOGGER.info("Loading and merging UCI datasets")
    X, y = load_uci_combined()

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    prep = make_preprocess_pipeline()
    X_train_arr = prep.fit_transform(X_train)
    X_test_arr = prep.transform(X_test)

    X_train_df = pd.DataFrame(X_train_arr, columns=UCI_FEATURES, index=X_train.index)
    X_test_df = pd.DataFrame(X_test_arr, columns=UCI_FEATURES, index=X_test.index)

    use_gpu = gpu_available()
    LOGGER.info("GPU available: %s", use_gpu)

    LOGGER.info("Running Optuna for XGBoost (50 trials)")
    best_xgb = tune_xgboost(X_train_df, y_train, use_gpu=use_gpu, n_trials=50)
    xgb_params = suggest_xgb_params(optuna.trial.FixedTrial(best_xgb), use_gpu=use_gpu)

    LOGGER.info("Running Optuna for CatBoost (50 trials)")
    best_cat = tune_catboost(X_train_df, y_train, use_gpu=use_gpu, n_trials=50)
    cat_params = suggest_cat_params(optuna.trial.FixedTrial(best_cat), use_gpu=use_gpu)

    lgb_params = {
        "n_estimators": 400,
        "learning_rate": 0.025,
        "num_leaves": 23,
        "max_depth": 6,
        "subsample": 0.82,
        "colsample_bytree": 0.82,
        "reg_alpha": 0.4,
        "reg_lambda": 1.2,
        "min_child_samples": 40,
        "random_state": RANDOM_STATE,
    }
    if use_gpu:
        lgb_params["device_type"] = "gpu"

    models = {}
    LOGGER.info("Training base models")

    X_sub_train, X_sub_val, y_sub_train, y_sub_val = train_test_split(
        X_train_df,
        y_train,
        test_size=0.15,
        random_state=RANDOM_STATE,
        stratify=y_train,
    )

    xgb_model = XGBClassifier(**xgb_params)
    xgb_model.fit(
        X_sub_train,
        y_sub_train,
        eval_set=[(X_sub_val, y_sub_val)],
        verbose=False,
    )
    models["XGBoost"] = xgb_model

    cat_model = CatBoostClassifier(**cat_params)
    cat_model.fit(X_sub_train, y_sub_train, eval_set=(X_sub_val, y_sub_val), verbose=0)
    models["CatBoost"] = cat_model

    try:
        lgb_model = lgb.LGBMClassifier(**lgb_params)
        lgb_model.fit(X_train_df, y_train)
    except Exception:
        lgb_params.pop("device_type", None)
        lgb_model = lgb.LGBMClassifier(**lgb_params)
        lgb_model.fit(X_train_df, y_train)
    models["LightGBM"] = lgb_model

    estimators = [("xgb", xgb_model), ("cat", cat_model), ("lgbm", lgb_model)]
    stacking_model = StackingClassifier(
        estimators=estimators,
        final_estimator=LogisticRegression(
            max_iter=1500,
            C=0.35,
            penalty="l2",
            random_state=RANDOM_STATE,
        ),
        cv=5,
        n_jobs=-1,
        passthrough=False,
    )
    stacking_model.fit(X_train_df, y_train)
    models["Stacking"] = stacking_model

    LOGGER.info("Computing holdout metrics")
    model_results = {name: compute_metrics(model, X_test_df, y_test) for name, model in models.items()}

    LOGGER.info("Running CV metrics")
    cv_models = {
        "XGBoost": XGBClassifier(**xgb_params),
        "CatBoost": CatBoostClassifier(**cat_params),
        "LightGBM": lgb.LGBMClassifier(**{k: v for k, v in lgb_params.items() if k != "device_type"}),
        "Stacking": StackingClassifier(
            estimators=[
                ("xgb", XGBClassifier(**xgb_params)),
                ("cat", CatBoostClassifier(**cat_params)),
                ("lgbm", lgb.LGBMClassifier(**{k: v for k, v in lgb_params.items() if k != "device_type"})),
            ],
            final_estimator=LogisticRegression(
                max_iter=1500,
                C=0.35,
                penalty="l2",
                random_state=RANDOM_STATE,
            ),
            cv=5,
            n_jobs=-1,
        ),
    }
    cv_results = run_cross_validation(cv_models, X_train_df, y_train)

    LOGGER.info("Running external validation on cardio_train")
    X_cardio, y_cardio, _ = load_cardio_train()
    X_cardio_arr = prep.transform(X_cardio)
    X_cardio_df = pd.DataFrame(X_cardio_arr, columns=UCI_FEATURES)
    ext_prob = stacking_model.predict_proba(X_cardio_df)[:, 1]
    external_auc = float(roc_auc_score(y_cardio, ext_prob))

    LOGGER.info("Saving models")
    with open(MODEL_DIR / "xgboost_model.pkl", "wb") as f:
        pickle.dump(xgb_model, f)
    joblib.dump(cat_model, MODEL_DIR / "catboost_model.pkl")
    joblib.dump(lgb_model, MODEL_DIR / "lgbm_model.pkl")
    joblib.dump(stacking_model, MODEL_DIR / "stacking_model.pkl")
    joblib.dump(prep, MODEL_DIR / "module01_preprocessor.joblib")

    feat_imp = plot_feature_importances(xgb_model, cat_model, UCI_FEATURES)
    plot_roc_pr(models, X_test_df, y_test)
    plot_conf_mats(model_results, y_test)
    plot_cv_distribution(cv_results)
    plot_learning_curves_xgb(X_train_df, y_train, xgb_params)

    write_report(model_results, cv_results, external_auc, feat_imp)

    (Path(__file__).resolve().parent / "model_metadata.json").write_text(
        json.dumps(
            {
                "best_xgb_params": best_xgb,
                "best_cat_params": best_cat,
                "runtime_sec": time.time() - start,
                "used_gpu": use_gpu,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    LOGGER.info("Module 01 complete in %.2f sec", time.time() - start)


if __name__ == "__main__":
    main()
