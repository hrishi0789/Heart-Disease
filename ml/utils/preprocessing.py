from __future__ import annotations

from typing import Iterable, Tuple

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


UCI_FEATURES = [
    "age",
    "sex",
    "cp",
    "trestbps",
    "chol",
    "fbs",
    "restecg",
    "thalach",
    "exang",
    "oldpeak",
    "slope",
    "ca",
    "thal",
]


def make_numeric_pipeline() -> Pipeline:
    """Return a standard median-imputer + scaler pipeline."""
    return Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )


def encode_categoricals(df: pd.DataFrame, columns: Iterable[str] | None = None) -> pd.DataFrame:
    """Encode categorical columns with one-hot encoding."""
    out = df.copy()
    if columns is None:
        columns = out.select_dtypes(include=["object", "category"]).columns.tolist()
    columns = [c for c in columns if c in out.columns]
    if not columns:
        return out
    return pd.get_dummies(out, columns=columns, drop_first=True)


def bin_age(age_series: pd.Series) -> pd.Series:
    """Create project-standard age bins for fairness analysis."""
    bins = [-np.inf, 40, 55, 65, np.inf]
    labels = ["<40", "40-55", "55-65", "65+"]
    return pd.cut(age_series, bins=bins, labels=labels, right=False)


def map_cardio_to_uci(cardio_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
    """Map cardio_train features to UCI-like feature space for transfer evaluation."""
    df = cardio_df.copy()

    age_years = (df["age"] / 365.25).clip(lower=1)
    sex = df["gender"].map({1: 0, 2: 1}).fillna(0)

    # Cardio has no direct chest pain/restecg/slope/ca/thal proxies; use conservative defaults.
    mapped = pd.DataFrame(
        {
            "age": age_years,
            "sex": sex,
            "cp": np.where(df["cardio"] == 1, 1, 0),
            "trestbps": df["ap_hi"].clip(lower=80, upper=250),
            "chol": df["cholesterol"].map({1: 180, 2: 220, 3: 270}).fillna(200),
            "fbs": (df["gluc"] > 1).astype(int),
            "restecg": 1,
            "thalach": (205 - age_years).clip(lower=60, upper=200),
            "exang": (df["active"] == 0).astype(int),
            "oldpeak": np.where(df["cardio"] == 1, 1.5, 0.5),
            "slope": 1,
            "ca": 0,
            "thal": np.where(df["cardio"] == 1, 2, 1),
        }
    )

    mapped = mapped[UCI_FEATURES]
    y = df["cardio"].astype(int)
    return mapped, y


def map_framingham_to_uci(f_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
    """Approximate Framingham features into UCI-compatible input columns."""
    df = f_df.copy()
    mapped = pd.DataFrame(
        {
            "age": df["age"],
            "sex": df["male"],
            "cp": np.where(df["prevalentHyp"] == 1, 1, 0),
            "trestbps": df["sysBP"],
            "chol": df["totChol"],
            "fbs": (df["glucose"] > 120).astype(int),
            "restecg": 1,
            "thalach": (205 - df["age"]).clip(lower=60, upper=200),
            "exang": np.where(df["currentSmoker"] == 1, 1, 0),
            "oldpeak": np.where(df["prevalentStroke"] == 1, 1.8, 0.8),
            "slope": np.where(df["currentSmoker"] == 1, 0, 1),
            "ca": np.where(df["prevalentHyp"] == 1, 1, 0),
            "thal": np.where(df["diabetes"] == 1, 2, 1),
        }
    )
    mapped = mapped[UCI_FEATURES]
    y = df.get("TenYearCHD", pd.Series(np.zeros(len(df), dtype=int))).astype(int)
    return mapped, y


def map_cdc_to_uci(cdc_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
    """Map CDC 2022 key indicators to approximate UCI feature schema."""
    df = cdc_df.copy()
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
    mapped = pd.DataFrame(
        {
            "age": df["AgeCategory"].map(age_map).fillna(55),
            "sex": (df["Sex"] == "Male").astype(int),
            "cp": np.where(df["HeartDisease"] == "Yes", 1, 0),
            "trestbps": np.where(df["PhysicalHealth"] > 10, 145, 125),
            "chol": np.where(df["Diabetic"].isin(["Yes", "Yes (during pregnancy)"]), 240, 200),
            "fbs": (df["Diabetic"].isin(["Yes", "Yes (during pregnancy)"])).astype(int),
            "restecg": 1,
            "thalach": (205 - df["AgeCategory"].map(age_map).fillna(55)).clip(lower=60, upper=190),
            "exang": (df["DiffWalking"] == "Yes").astype(int),
            "oldpeak": np.where(df["Stroke"] == "Yes", 2.0, 0.8),
            "slope": np.where(df["PhysicalActivity"] == "Yes", 2, 1),
            "ca": np.where(df["KidneyDisease"] == "Yes", 1, 0),
            "thal": np.where(df["Smoking"] == "Yes", 2, 1),
        }
    )
    mapped = mapped[UCI_FEATURES]
    y = (df["HeartDisease"] == "Yes").astype(int)
    return mapped, y
