from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np
import pandas as pd

from utils.preprocessing import UCI_FEATURES, encode_categoricals, map_cardio_to_uci


LOGGER = logging.getLogger(__name__)


def _ml_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _resolve_data_file(file_name: str, subdir: str | None = None) -> Path:
    root = _ml_root()
    candidates = []
    if subdir:
        candidates.extend(
            [
                root / "data" / subdir / file_name,
                root / subdir / file_name,
            ]
        )
    else:
        candidates.extend([root / "data" / file_name, root / file_name])

    for p in candidates:
        if p.exists():
            return p
    return candidates[0]


def load_uci_combined() -> Tuple[pd.DataFrame, pd.Series]:
    """Load, merge, and deduplicate UCI-style heart disease datasets."""
    heart_path = _resolve_data_file("heart.csv")
    merged_path = _resolve_data_file("cleaned_merged_heart_dataset.csv")

    if not heart_path.exists() or not merged_path.exists():
        raise FileNotFoundError(
            f"Missing UCI files. Expected at {heart_path} and {merged_path}."
        )

    df1 = pd.read_csv(heart_path)
    df2 = pd.read_csv(merged_path)

    if "thalachh" in df2.columns and "thalach" not in df2.columns:
        df2 = df2.rename(columns={"thalachh": "thalach"})

    expected = UCI_FEATURES + ["target"]
    for col in expected:
        if col not in df1.columns:
            raise ValueError(f"heart.csv missing column: {col}")
        if col not in df2.columns:
            raise ValueError(f"cleaned_merged_heart_dataset.csv missing column: {col}")

    combined = pd.concat([df1[expected], df2[expected]], ignore_index=True)
    combined = combined.drop_duplicates().reset_index(drop=True)

    X = combined[UCI_FEATURES].copy()
    y = combined["target"].astype(int).copy()

    for c in X.columns:
        X[c] = pd.to_numeric(X[c], errors="coerce")
    X = X.fillna(X.median(numeric_only=True))

    return X, y


def load_cardio_train() -> Tuple[pd.DataFrame, pd.Series, pd.DataFrame]:
    """Load cardio_train and return mapped UCI-space features, target, and raw frame."""
    path = _resolve_data_file("cardio_train.csv")
    if not path.exists():
        raise FileNotFoundError(f"Missing cardio_train.csv at {path}")

    raw = pd.read_csv(path, sep=";")
    X_mapped, y = map_cardio_to_uci(raw)
    X_mapped = X_mapped.fillna(X_mapped.median(numeric_only=True))
    return X_mapped, y, raw


def load_framingham() -> pd.DataFrame:
    """Load Framingham cohort with median-imputed numeric columns."""
    path = _resolve_data_file("framingham.csv")
    if not path.exists():
        raise FileNotFoundError(f"Missing framingham.csv at {path}")
    df = pd.read_csv(path)

    for col in df.columns:
        # Pandas 3 removed tolerant string mode here; coerce preserves robust numeric conversion.
        df[col] = pd.to_numeric(df[col], errors="coerce")

    num_cols = df.select_dtypes(include=[np.number]).columns
    if len(num_cols) > 0:
        df[num_cols] = df[num_cols].fillna(df[num_cols].median())
    return df


def load_cdc_2022() -> pd.DataFrame:
    """Load CDC 2022 key indicators with categorical encoding where needed."""
    path = _resolve_data_file("heart_2020_cleaned.csv")
    if not path.exists():
        raise FileNotFoundError(f"Missing heart_2020_cleaned.csv at {path}")

    df = pd.read_csv(path)
    bool_like_cols = [
        "Smoking",
        "AlcoholDrinking",
        "Stroke",
        "DiffWalking",
        "PhysicalActivity",
        "Asthma",
        "KidneyDisease",
        "SkinCancer",
    ]
    for col in bool_like_cols:
        if col in df.columns:
            df[col] = (df[col].astype(str).str.lower() == "yes").astype(int)

    if "HeartDisease" in df.columns:
        df["HeartDiseaseBinary"] = (df["HeartDisease"].astype(str).str.lower() == "yes").astype(int)

    return encode_categoricals(df)


def _read_nonempty_csv(path: Path) -> Optional[pd.DataFrame]:
    if not path.exists() or path.stat().st_size == 0:
        return None
    df = pd.read_csv(path)
    if df.empty:
        return None
    return df


def load_mimic(path: str = "ml/data/clinical/") -> Optional[Dict[str, pd.DataFrame]]:
    """Load selected MIMIC-III tables and derive ischemic-heart-disease cohort.

    Returns None if required files are missing/empty.
    """
    root = _ml_root()
    p = Path(path)
    if not p.is_absolute():
        p = root / "data" / "clinical"
        if not p.exists():
            p = root / "clinical"

    admissions = _read_nonempty_csv(p / "admissions.csv") or _read_nonempty_csv(p / "ADMISSIONS.csv")
    patients = _read_nonempty_csv(p / "patients.csv") or _read_nonempty_csv(p / "PATIENTS.csv")
    diagnoses = _read_nonempty_csv(p / "diagnoses_icd.csv") or _read_nonempty_csv(p / "DIAGNOSES_ICD.csv")

    if admissions is None or patients is None or diagnoses is None:
        LOGGER.warning(
            "MIMIC clinical cohort skipped: admissions/patients/diagnoses_icd missing or empty."
        )
        return None

    required = {"subject_id", "hadm_id", "icd9_code"}
    if not required.issubset(diagnoses.columns):
        LOGGER.warning("MIMIC diagnoses_icd does not include required columns: %s", required)
        return None

    code = diagnoses["icd9_code"].astype(str).str.extract(r"(\d+)")[0]
    code_num = pd.to_numeric(code, errors="coerce")
    ihd = diagnoses[code_num.between(410, 414, inclusive="both")].copy()
    ihd_ids = ihd[["subject_id", "hadm_id"]].drop_duplicates()

    cohort = ihd_ids.merge(admissions, on=["subject_id", "hadm_id"], how="left")
    cohort = cohort.merge(patients, on="subject_id", how="left", suffixes=("_adm", "_pat"))

    return {
        "admissions": admissions,
        "patients": patients,
        "diagnoses_icd": diagnoses,
        "ihd_cohort": cohort,
    }
