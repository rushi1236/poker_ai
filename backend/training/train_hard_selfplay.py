# backend/training/train_hard_selfplay.py
"""
Hard Bot Self-Play Training
Hard PPO trains against the trained Medium PPO bot as opponent.
This forces genuine skill separation — hard must learn to beat
a real trained opponent, not a heuristic.

COMMAND:
    cd ~/poker/backend
    nohup python training/train_hard_selfplay.py \
      > logs/train_hard_selfplay.log 2>&1 &
    echo $! > logs/train_hard_selfplay.pid
"""

import os
import sys
import time

import gymnasium as _gym
import numpy as np
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import (
    BaseCallback,
    CheckpointCallback,
    EvalCallback,
)
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.vec_env import DummyVecEnv, VecMonitor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.poker_env import RANKS, SUITS, PokerEnv

MEDIUM_MODEL_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data/models/medium/ppo_medium_v2")
HARD_SAVE_DIR = "data/models/hard_selfplay"


# -------------------------
# Self-play environment
# -------------------------
class SelfPlayPokerEnv(PokerEnv):
    """
    PokerEnv where the opponent IS the trained Medium PPO bot.
    Hard bot must learn to beat a real trained opponent.
    """

    def __init__(self, opponent_model_path: str):
        super().__init__()
        custom = {
            "observation_space": _gym.spaces.Box(
                0.0, 1.0, shape=(17,), dtype=np.float32
            ),
            "action_space": _gym.spaces.Discrete(3),
        }
        self.opponent_model = PPO.load(
            opponent_model_path, custom_objects=custom
        )
        print(f"✅ Opponent (Medium PPO) loaded: {opponent_model_path}")

    def _opponent_response(self, raise_amt: int, old_bet: int) -> int:
        """
        Use Medium PPO to decide opponent action.
        Builds the same obs vector the opponent was trained on.
        """
        obs = self._get_opponent_obs()
        action, _ = self.opponent_model.predict(obs, deterministic=False)
        return int(action)

    def _get_opponent_obs(self) -> np.ndarray:
        """
        Build obs from OPPONENT perspective (mirror of _get_obs).
        Opponent's hole = self.opponent_hole
        Opponent's stack = self.opponent_stack
        """
        obs = np.zeros(17, dtype=np.float32)
        hole = self.opponent_hole

        if len(hole) >= 2:
            obs[0] = RANKS.index(hole[0][0]) / 12.0
            obs[1] = SUITS.index(hole[0][1]) / 3.0
            obs[2] = RANKS.index(hole[1][0]) / 12.0
            obs[3] = SUITS.index(hole[1][1]) / 3.0

        board_cards = [c for c in self.board if c]
        for i, card in enumerate(board_cards[:5]):
            obs[4 + i] = RANKS.index(card[0]) / 12.0
            obs[9 + i] = SUITS.index(card[1]) / 3.0

        obs[14] = min(self.pot / 2000.0, 1.0)
        obs[15] = min(self.current_bet / 500.0, 1.0)
        obs[16] = min(self.opponent_stack / 1000.0, 1.0)

        return obs


# -------------------------
# Progress callback
# -------------------------
class ProgressCallback(BaseCallback):
    def __init__(self, check_freq: int = 10_000):
        super().__init__()
        self.check_freq = check_freq
        self.start = time.time()

    def _on_step(self) -> bool:
        if self.n_calls % self.check_freq == 0:
            elapsed = time.time() - self.start
            rate = self.num_timesteps / elapsed if elapsed > 0 else 0
            remaining = max(0, 5_000_000 - self.num_timesteps)
            eta = remaining / rate / 3600 if rate > 0 else 0

            vl = self.logger.name_to_value.get("train/value_loss", 0)
            el = self.logger.name_to_value.get("rollout/ep_len_mean", 0)
            er = self.logger.name_to_value.get("rollout/ep_rew_mean", 0)
            ev = self.logger.name_to_value.get("train/explained_variance", 0)

            print(
                f"\n[{self.num_timesteps:>8,}/5,000,000]  "
                f"ep_len={el:.1f}  ep_rew={er:+.2f}  "
                f"value_loss={vl:.1f}  exp_var={ev:.3f}  "
                f"fps={rate:.0f}  eta={eta:.2f}h"
            )

            if self.num_timesteps > 100_000:
                if vl < 200:
                    print("  ✅ value_loss healthy")
                else:
                    print("  ⚠️  value_loss high")
                if ev > 0.3:
                    print("  ✅ explained_variance good")

        return True


# -------------------------
# Main
# -------------------------
def main():
    os.makedirs(HARD_SAVE_DIR, exist_ok=True)
    os.makedirs(f"{HARD_SAVE_DIR}/best", exist_ok=True)
    os.makedirs(f"{HARD_SAVE_DIR}/eval_logs", exist_ok=True)
    os.makedirs("logs", exist_ok=True)

    print("\n" + "=" * 70)
    print("HARD BOT SELF-PLAY TRAINING")
    print("Opponent: Trained Medium PPO (1M steps)")
    print("Goal: Hard learns to beat Medium → genuine skill gap")
    print("=" * 70 + "\n")

    def make_env():
        env = SelfPlayPokerEnv(MEDIUM_MODEL_PATH)
        return Monitor(env)

    vec_env = VecMonitor(DummyVecEnv([make_env]))
    eval_env = VecMonitor(DummyVecEnv([make_env]))

    model = PPO(
        "MlpPolicy",
        vec_env,
        learning_rate=1e-4,
        n_steps=2048,
        batch_size=64,
        n_epochs=15,
        gamma=0.99,
        gae_lambda=0.95,
        clip_range=0.2,
        target_kl=0.015,
        ent_coef=0.005,
        vf_coef=0.5,
        normalize_advantage=True,
        verbose=1,
        seed=42,
        tensorboard_log=f"{HARD_SAVE_DIR}/tb",
    )

    callbacks = [
        CheckpointCallback(
            save_freq=200_000,
            save_path=HARD_SAVE_DIR,
            name_prefix="ppo_hard_selfplay",
        ),
        EvalCallback(
            eval_env,
            best_model_save_path=f"{HARD_SAVE_DIR}/best",
            log_path=f"{HARD_SAVE_DIR}/eval_logs",
            eval_freq=50_000,
            n_eval_episodes=20,
            deterministic=True,
        ),
        ProgressCallback(check_freq=10_000),
    ]

    print("🚀 Training started. Hard bot learns against Medium PPO.\n")
    t0 = time.time()

    try:
        model.learn(total_timesteps=5_000_000, callback=callbacks)
        elapsed = time.time() - t0
        print(f"\n✅ Training done in {elapsed/3600:.2f} hours")
    except KeyboardInterrupt:
        print("\n⚠️  Interrupted — saving current model")
    finally:
        path = f"{HARD_SAVE_DIR}/ppo_hard_selfplay_5M.zip"
        model.save(path)
        print(f"✅ Saved: {path}")
        print(f"   Best:  {HARD_SAVE_DIR}/best/best_model.zip")
        print("\nNext steps:")
        print("  1. Update bots/bots.py PPO_HARD_PATH:")
        print('     PPO_HARD_PATH = BACKEND_DIR / "data/models/hard_selfplay/ppo_hard_selfplay_5M.zip"')
        print("  2. python tools/head_to_head.py --matchup hard-medium --hands 500")


if __name__ == "__main__":
    main()
