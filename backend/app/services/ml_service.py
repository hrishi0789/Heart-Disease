from __future__ import annotations

import logging
import pickle
import sys
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import torch

from app.config import get_settings

LOGGER = logging.getLogger(__name__)


class ModelRegistry:
    def __init__(self) -> None:
        self._models: dict[str, Any] = {
            "xgboost": None,
            "catboost": None,
            "lgbm": None,
            "stacking": None,
            "calibrated_platt": None,
            "calibrated_isotonic": None,
            "time_xgb_regressor": None,
            "time_lstm": None,
            "nn_recommender": None,
            "q_table": None,
            "dqn_model": None,
            "module01_preprocessor": None,
        }

    def set(self, name: str, value: Any) -> None:
        self._models[name] = value

    def get(self, name: str) -> Any:
        return self._models.get(name)

    def loaded_count(self) -> int:
        return sum(1 for v in self._models.values() if v is not None)

    def as_dict(self) -> dict[str, Any]:
        return self._models


registry = ModelRegistry()


def _model_path(*parts: str) -> Path:
    settings = get_settings()
    backend_root = Path(__file__).resolve().parents[2]
    return (backend_root / settings.ML_MODELS_PATH / Path(*parts)).resolve()


def _safe_load(name: str, loader, path: Path) -> None:
    if not path.exists():
        LOGGER.warning("Model file missing for %s: %s", name, path)
        registry.set(name, None)
        return

    try:
        registry.set(name, loader(path))
        LOGGER.info("Loaded model %s from %s", name, path)
    except Exception as exc:
        LOGGER.warning("Failed to load model %s at %s: %s", name, path, exc)
        registry.set(name, None)


def load_models() -> ModelRegistry:
    _safe_load("xgboost", lambda p: pickle.load(open(p, "rb")), _model_path("xgboost_model.pkl"))
    _safe_load("catboost", joblib.load, _model_path("catboost_model.pkl"))
    _safe_load("lgbm", joblib.load, _model_path("lgbm_model.pkl"))
    _safe_load("stacking", joblib.load, _model_path("stacking_model.pkl"))

    _safe_load("calibrated_platt", joblib.load, _model_path("calibrated_xgb_platt.pkl"))
    _safe_load("calibrated_isotonic", joblib.load, _model_path("calibrated_xgb_isotonic.pkl"))

    _safe_load("time_xgb_regressor", lambda p: pickle.load(open(p, "rb")), _model_path("time_xgb_regressor.pkl"))

    def _load_lstm(_: Path):
        state = torch.load(_model_path("time_lstm.pt"), map_location="cpu")
        return state

    _safe_load("time_lstm", _load_lstm, _model_path("time_lstm.pt"))
    _safe_load("nn_recommender", joblib.load, _model_path("nn_recommender.pkl"))

    def _load_q(p: Path):
        return np.load(p, allow_pickle=True).item()

    _safe_load("q_table", _load_q, _model_path("q_table.npy"))

    def _load_dqn(p: Path):
        try:
            # Older artifacts may reference private NumPy module paths from newer builds.
            # Add aliases so pickle-based model loading can resolve them in this environment.
            try:
                import numpy.core as np_core
                import numpy.core.numeric as np_core_numeric
                import numpy.random._pickle as np_random_pickle

                sys.modules.setdefault("numpy._core", np_core)
                sys.modules.setdefault("numpy._core.numeric", np_core_numeric)

                # Newer NumPy pickles may pass a BitGenerator class instead of a string name.
                # NumPy 1.26 expects a string, so provide a backward-compatible constructor.
                original_ctor = np_random_pickle.__bit_generator_ctor

                def _compat_bit_generator_ctor(bit_generator_name="MT19937"):
                    if isinstance(bit_generator_name, type) and issubclass(bit_generator_name, np.random.BitGenerator):
                        return bit_generator_name
                    return original_ctor(bit_generator_name)

                np_random_pickle.__bit_generator_ctor = _compat_bit_generator_ctor
            except Exception:
                pass

            from stable_baselines3 import DQN

            try:
                return DQN.load(str(p))
            except Exception as exc:
                # Some legacy artifacts may not deserialize Gym spaces correctly across versions.
                # Retry with explicit spaces inferred from the saved policy (13 features, 6 actions).
                if "observation_space" in str(exc) or "action_space" in str(exc):
                    from gymnasium import spaces

                    fallback_obs_space = spaces.Box(
                        low=-np.inf,
                        high=np.inf,
                        shape=(13,),
                        dtype=np.float32,
                    )
                    fallback_action_space = spaces.Discrete(6)
                    return DQN.load(
                        str(p),
                        custom_objects={
                            "observation_space": fallback_obs_space,
                            "action_space": fallback_action_space,
                        },
                    )
                raise
        except Exception as exc:
            LOGGER.warning("DQN load skipped: %s", exc)
            return None

    _safe_load("dqn_model", _load_dqn, _model_path("dqn_model.zip"))
    _safe_load("module01_preprocessor", joblib.load, _model_path("module01_preprocessor.joblib"))

    return registry


def get_model(name: str):
    return registry.get(name)
