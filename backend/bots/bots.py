from pathlib import Path
import sys
from typing import Optional

try:
    from stable_baselines3 import PPO
except Exception:
    PPO = None

try:
    from backend.core.logging_config import setup_logging
except ImportError:
    from core.logging_config import setup_logging

from .easy_bot import EasyBot
from .hard_bot import HardBot
from .medium_bot import MediumBot


logger = setup_logging("backend.bots")
BACKEND_DIR = Path(__file__).resolve().parent.parent
CORE_DIR = BACKEND_DIR / "core"
PPO_MEDIUM_PATH = BACKEND_DIR / "data/models/medium/ppo_medium_final.zip"
PPO_HARD_PATH = BACKEND_DIR / "data/models/hard/ppo_hard_final.zip"

_PPO_MEDIUM_MODEL: Optional["PPO"] = None
_PPO_HARD_MODEL: Optional["PPO"] = None
_MODELS_LOADED = False
_LAST_MODEL_WARNING = ""


def _install_numpy_pickle_compat():
    try:
        import numpy as np
        import numpy.core.multiarray as multiarray
        import numpy.core.numeric as numeric

        if not hasattr(np, "_core"):
            import types

            np._core = types.ModuleType("numpy._core")
        np._core.numeric = numeric
        np._core.multiarray = multiarray

        sys.modules.setdefault("numpy._core", np._core)
        sys.modules.setdefault("numpy._core.numeric", numeric)
        sys.modules.setdefault("numpy._core.multiarray", multiarray)
    except Exception:
        pass


def _sb3_custom_objects():
    try:
        import gymnasium as gym
        import numpy as np
    except Exception:
        return None

    return {
        "_last_obs": None,
        "_last_episode_starts": None,
        "_last_original_obs": None,
        "observation_space": gym.spaces.Box(low=0.0, high=1.0, shape=(18,), dtype=np.float32),
        "action_space": gym.spaces.Discrete(3),
    }


def load_model_from_path(model_path: str | Path):
    path = Path(model_path)
    if PPO is None or not path.exists():
        return None

    _install_numpy_pickle_compat()
    custom_objects = _sb3_custom_objects()
    if custom_objects is not None:
        return PPO.load(str(path), custom_objects=custom_objects)
    return PPO.load(str(path))


def get_checkpoint_paths() -> dict:
    return {
        "medium_final": str(PPO_MEDIUM_PATH),
        "hard_final": str(PPO_HARD_PATH),
        "hard_best": str(BACKEND_DIR / "data/models/hard/best/best_model.zip"),
        "medium_best": str(BACKEND_DIR / "data/models/medium/best/best_model.zip"),
    }


def _load_global_models():
    try:
        import numpy as np
        if not hasattr(np, "_core"):
            import types

            np._core = types.ModuleType("numpy._core")
            np._core.numeric = np.core.numeric
        sys.modules.setdefault("numpy._core", np._core if hasattr(np, "_core") else np.core)
        sys.modules.setdefault("numpy._core.numeric", np.core.numeric)
    except Exception:
        pass
    _install_numpy_pickle_compat()

    global _PPO_MEDIUM_MODEL, _PPO_HARD_MODEL, _MODELS_LOADED, _LAST_MODEL_WARNING

    if _MODELS_LOADED:
        return

    _LAST_MODEL_WARNING = ""
    custom_objects = _sb3_custom_objects()

    if PPO is None:
        logger.warning("stable_baselines3 is unavailable; skipping PPO model load")
    else:
        try:
            if PPO_MEDIUM_PATH.exists():
                if custom_objects is not None:
                    _PPO_MEDIUM_MODEL = PPO.load(
                        str(PPO_MEDIUM_PATH),
                        custom_objects=custom_objects,
                    )
                else:
                    _PPO_MEDIUM_MODEL = PPO.load(str(PPO_MEDIUM_PATH))
                logger.info(f"✅ Medium PPO loaded from {PPO_MEDIUM_PATH}")
            else:
                logger.warning(f"Medium PPO not found at {PPO_MEDIUM_PATH}")
        except Exception as error:
            logger.warning(f"Medium PPO load failed: {error}")

        try:
            if PPO_HARD_PATH.exists():
                if custom_objects is not None:
                    _PPO_HARD_MODEL = PPO.load(
                        str(PPO_HARD_PATH),
                        custom_objects=custom_objects,
                    )
                else:
                    _PPO_HARD_MODEL = PPO.load(str(PPO_HARD_PATH))
                logger.info(f"✅ Hard PPO loaded from {PPO_HARD_PATH}")
            else:
                logger.warning(f"Hard PPO not found at {PPO_HARD_PATH}")
        except Exception as error:
            logger.warning(f"Hard PPO load failed: {error}")

    if _PPO_MEDIUM_MODEL is None and _PPO_HARD_MODEL is None:
        _LAST_MODEL_WARNING = (
            "⚠️  FALLBACK MODE ACTIVE: PPO models failed to load. \n"
            "     Medium bot using pot-odds heuristic. Hard bot using GTO heuristic.\n"
            "     Difficulty gap is meaningful but NOT ML-based.\n"
            "     Fix: pip install 'numpy<2.0' then restart."
        )
        logger.warning(_LAST_MODEL_WARNING)

    _MODELS_LOADED = True


def get_model_status() -> dict:
    _load_global_models()
    return {
        "medium_loaded": _PPO_MEDIUM_MODEL is not None,
        "hard_loaded": _PPO_HARD_MODEL is not None,
        "warning": _LAST_MODEL_WARNING,
        "medium_path": str(PPO_MEDIUM_PATH),
        "hard_path": str(PPO_HARD_PATH),
    }


def create_bot(name: str, difficulty: str):
    _load_global_models()

    normalized = (difficulty or "medium").lower()
    if normalized == "easy":
        return EasyBot(name)
    if normalized == "medium":
        return MediumBot(name, model=_PPO_MEDIUM_MODEL)
    if normalized == "hard":
        return HardBot(name, model=_PPO_HARD_MODEL)
    raise ValueError(f"Unknown bot difficulty: {difficulty}")


class PokerBot:
    def __init__(self, name: str, difficulty: str = "medium"):
        self._impl = create_bot(name, difficulty)
        self.name = self._impl.name
        self.difficulty = self._impl.difficulty

    def decide_action(self, game_state: dict, player_id: str) -> dict:
        return self._impl.decide_action(game_state, player_id)

    def __getattr__(self, item):
        return getattr(self._impl, item)
