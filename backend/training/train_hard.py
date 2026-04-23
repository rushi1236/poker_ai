# backend/training/train_hard.py
"""
Hard Bot PPO Training Script — v2 (fixed)

KEY FIXES vs v1:
- target_kl=0.015 added to PPO — stops policy regression late in training
- n_epochs fixed at 15 (was dynamically computed, caused instability)
- normalize_advantage=True by default
- save-dir default → data/models/hard (canonical path per SPEC.md)
- eval-freq default → 50_000 (catch best model sooner)
- eval-episodes default → 20 (reliable eval signal)
- checkpoint-freq default → 200_000

TRAINING COMMAND (copy-paste):
    cd ~/poker/backend
    nohup python training/train_hard.py \
      --total-timesteps 5000000 \
      --save-dir data/models/hard \
      --normalize-advantages \
      --eval-freq 50000 \
      --eval-episodes 20 \
      --checkpoint-freq 200000 \
      > logs/train_hard_v2.log 2>&1 &
    echo $! > logs/train_hard_v2.pid

MEDIUM COMMAND (copy-paste):
    cd ~/poker/backend
    python training/train_medium.py \
      --total-timesteps 1000000 \
      --save-dir data/models/medium \
      --normalize-advantages \
      --eval-freq 50000 \
      --eval-episodes 20 \
      --checkpoint-freq 100000

After training:
    python tools/head_to_head.py --hands 500
"""

import os
import sys
import argparse
import importlib
import time
from typing import Callable

import gymnasium as gym
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import (
        DummyVecEnv,
        SubprocVecEnv,
        VecMonitor,
        VecNormalize,
        VecEnv,
        DummyVecEnv as SB3DummyVecEnv,
    )
    from stable_baselines3.common.callbacks import (
        CheckpointCallback,
        EvalCallback,
        BaseCallback,
    )
    from stable_baselines3.common.monitor import Monitor
    from stable_baselines3.common import logger as sb3_logger
except Exception as e:
    print(
        "ERROR: stable-baselines3 required. "
        "Install with: pip install 'stable-baselines3[extra]'"
    )
    raise


# ============================================================
# Opponent classes for PokerEnv
# train_hard uses PPOBotOpponent(frozen_medium) so hard
# trains against the frozen medium PPO model.
# ============================================================
class PPOBotOpponent:
    """
    Wraps a frozen SB3 PPO model for use as PokerEnv opponent.
    Implements the respond(env) -> int interface.
    The model must have observation_space.shape == (18,).
    Uses env._get_opponent_obs() so the frozen model sees
    state from its own perspective (its own hole cards as player).
    """

    def __init__(self, model):
        self.model = model

    def respond(self, env) -> int:
        opp_obs = env._get_opponent_obs()
        action, _ = self.model.predict(
            opp_obs[np.newaxis, :], deterministic=True
        )
        return int(action.item() if hasattr(action, "item") else action[0])


# -------------------------
# Reward scaler wrapper
# -------------------------
class RewardScaler(gym.RewardWrapper):
    def __init__(self, env, scale: float = 1.0):
        super().__init__(env)
        self.scale = scale

    def reward(self, reward):
        return reward * self.scale


# -------------------------
# Import env class utility
# -------------------------
def import_env_class(spec: str):
    if ":" in spec:
        module_name, class_name = spec.split(":")
    elif "." in spec:
        parts = spec.rsplit(".", 1)
        module_name, class_name = parts[0], parts[1]
    else:
        raise ValueError("env-spec must be module:Class or module.ClassName")

    module = importlib.import_module(module_name)
    return getattr(module, class_name)


# -------------------------
# Defensive make_vec_env
# -------------------------
def make_vec_env(
    env_cls: Callable,
    n_envs: int,
    seed: int,
    reward_scale: float,
    normalize_vec: bool,
):
    def make_env(i):
        def _init():
            env = env_cls()
            env = Monitor(env)
            if reward_scale != 1.0:
                env = RewardScaler(env, scale=reward_scale)
            return env

        _init.seed = seed + i
        return _init

    main_path = sys.argv[0] if len(sys.argv) > 0 else None
    running_from_stdin = (main_path in (None, "", "<stdin>")) or (
        not os.path.exists(main_path)
    )
    use_subproc = (n_envs > 1) and (not running_from_stdin)

    if use_subproc:
        try:
            vec = SubprocVecEnv([make_env(i) for i in range(n_envs)])
        except Exception as e:
            print(f"[warning] SubprocVecEnv failed, falling back to DummyVecEnv: {e}")
            vec = DummyVecEnv([make_env(i) for i in range(n_envs)])
    else:
        vec = DummyVecEnv([make_env(i) for i in range(max(1, n_envs))])

    vec = VecMonitor(vec)

    if normalize_vec:
        vec = VecNormalize(vec, norm_obs=True, norm_reward=False, clip_obs=10.0)

    return vec


# -------------------------
# Single eval vec env
# -------------------------
def make_single_eval_vecenv(env_cls: Callable, reward_scale: float = 1.0):
    def _init():
        env = env_cls()
        env = Monitor(env)
        if reward_scale != 1.0:
            env = RewardScaler(env, scale=reward_scale)
        return env

    return SB3DummyVecEnv([_init])


# -------------------------
# LR reduce callback
# Halves LR when value_loss stays above threshold — prevents runaway critic
# -------------------------
class LRReduceOnValueLoss(BaseCallback):
    def __init__(
        self,
        model,
        thresh: float = 400.0,
        factor: float = 0.5,
        patience: int = 2,
        verbose: int = 1,
    ):
        super().__init__(verbose=verbose)
        self.thresh = float(thresh)
        self.factor = float(factor)
        self.patience = int(patience)
        self.counter = 0
        self.model_ref = model

    def _on_step(self) -> bool:
        try:
            try:
                val = sb3_logger.get_value("train/value_loss")
            except Exception:
                val = None
                try:
                    current = getattr(sb3_logger, "Logger", None)
                    if (
                        current is not None
                        and hasattr(current, "CURRENT")
                        and current.CURRENT is not None
                    ):
                        val = current.CURRENT.name_to_value.get("train/value_loss")
                except Exception:
                    val = None

            if val is None:
                return True

            val = float(val)
            if val > self.thresh:
                self.counter += 1
            else:
                self.counter = 0

            if self.counter >= self.patience:
                try:
                    optim = self.model_ref.policy.optimizer
                    for g in optim.param_groups:
                        old = g.get("lr", None)
                        if old is not None:
                            g["lr"] = old * self.factor
                    if self.verbose:
                        print(
                            f"[LRReduce] value_loss={val:.1f} >= {self.thresh}, "
                            f"halving lr at step {self.num_timesteps}"
                        )
                except Exception as e:
                    if self.verbose:
                        print(f"[LRReduce] failed to change LR: {e}")
                self.counter = 0
        except Exception:
            pass
        return True


# -------------------------
# Progress callback
# -------------------------
class ProgressCallback(BaseCallback):
    def __init__(self, check_freq: int = 10_000, verbose: int = 1):
        super().__init__(verbose)
        self.check_freq = check_freq
        self.start_time = time.time()

    def _on_step(self) -> bool:
        if self.n_calls % self.check_freq == 0:
            elapsed = time.time() - self.start_time
            rate = self.num_timesteps / elapsed if elapsed > 0 else 0
            total = self.locals.get("total_timesteps", 5_000_000)
            remaining = max(0, total - self.num_timesteps)
            eta_h = (remaining / rate / 3600) if rate > 0 else 0

            value_loss = self.logger.name_to_value.get("train/value_loss", 0)
            ep_len = self.logger.name_to_value.get("rollout/ep_len_mean", 0)
            ep_rew = self.logger.name_to_value.get("rollout/ep_rew_mean", 0)
            exp_var = self.logger.name_to_value.get("train/explained_variance", 0)

            print(
                f"\n[{self.num_timesteps:>8,}/{total:,}]  "
                f"ep_len={ep_len:.1f}  ep_rew={ep_rew:+.2f}  "
                f"value_loss={value_loss:.1f}  exp_var={exp_var:.3f}  "
                f"fps={rate:.0f}  eta={eta_h:.2f}h"
            )

            # Health checks
            if self.num_timesteps > 100_000:
                if value_loss > 10_000:
                    print("  ⚠️  value_loss very high — reward scaling issue?")
                elif value_loss < 200:
                    print("  ✅ value_loss healthy")
                if ep_len > 20:
                    print("  ⚠️  ep_len_mean > 20 — raise cap not working?")
                elif ep_len < 12:
                    print("  ✅ ep_len healthy")
                if exp_var > 0.3:
                    print("  ✅ explained_variance good — value network converging")
                elif exp_var < 0.05 and self.num_timesteps > 500_000:
                    print("  ⚠️  explained_variance still low at 500k steps")

        return True


# -------------------------
# CLI
# -------------------------
def parse_args():
    p = argparse.ArgumentParser(
        description="Train Hard PPO poker bot (5M timesteps)"
    )
    p.add_argument(
        "--env-spec",
        type=str,
        default="core.poker_env:PokerEnv",
        help="Environment spec module:Class",
    )
    p.add_argument("--total-timesteps", type=int, default=5_000_000)
    p.add_argument("--n-envs", type=int, default=1)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument(
        "--learning-rate",
        type=float,
        default=1e-4,
        help="Lower than medium (0.0003) for stable 5M training",
    )
    p.add_argument("--n-steps", type=int, default=2048)
    p.add_argument("--batch-size", type=int, default=64)
    p.add_argument(
        "--n-epochs",
        type=int,
        default=15,
        help="Fixed at 15 (was dynamic — caused instability)",
    )
    p.add_argument("--gamma", type=float, default=0.99)
    p.add_argument("--gae-lambda", type=float, default=0.95)
    p.add_argument("--ent-coef", type=float, default=0.005)
    p.add_argument("--vf-coef", type=float, default=0.5)
    p.add_argument("--clip-range", type=float, default=0.2)
    p.add_argument(
        "--target-kl",
        type=float,
        default=0.015,
        help="Stop PPO update early if KL > threshold. Prevents late-training collapse.",
    )
    p.add_argument(
        "--reward-scale",
        type=float,
        default=1.0,
        help="Set 1.0 — env already applies REWARD_SCALE=0.01 internally",
    )
    p.add_argument(
        "--use-vecnormalize",
        action="store_true",
        help="Wrap training env in VecNormalize (not needed if env scales rewards)",
    )
    p.add_argument(
        "--normalize-advantages",
        action="store_true",
        default=True,
        help="Enable advantage normalization in PPO (default: True)",
    )
    p.add_argument(
        "--checkpoint-freq",
        type=int,
        default=200_000,
        help="Save checkpoint every N timesteps",
    )
    p.add_argument(
        "--eval-freq",
        type=int,
        default=50_000,
        help="Evaluate every N timesteps (lower = catch best model sooner)",
    )
    p.add_argument(
        "--eval-episodes",
        type=int,
        default=20,
        help="Episodes per eval (20 = reliable signal without too much overhead)",
    )
    p.add_argument(
        "--save-dir",
        type=str,
        default="data/models/hard",
        help="Directory to save checkpoints and final model (canonical: data/models/hard)",
    )
    p.add_argument("--policy", type=str, default="MlpPolicy")
    p.add_argument(
        "--lr-thresh",
        type=float,
        default=400.0,
        help="Value loss threshold to trigger LR reduction",
    )
    p.add_argument("--lr-factor", type=float, default=0.5)
    p.add_argument("--lr-patience", type=int, default=2)
    p.add_argument(
        "--medium-model-path",
        type=str,
        default="data/models/medium/ppo_medium_final.zip",
        help="Path to frozen medium PPO model used as hard bot's opponent during training.",
    )
    return p.parse_args()


# -------------------------
# Main
# -------------------------
def main():
    args = parse_args()

    os.makedirs(args.save_dir, exist_ok=True)
    os.makedirs(os.path.join(args.save_dir, "best"), exist_ok=True)
    os.makedirs(os.path.join(args.save_dir, "eval_logs"), exist_ok=True)
    os.makedirs(os.path.join(args.save_dir, "tb"), exist_ok=True)

    print("\n" + "=" * 70)
    print("HARD BOT TRAINING — v2 (fixed)")
    print("=" * 70)
    print(f"  total_timesteps:     {args.total_timesteps:,}")
    print(f"  n_steps:             {args.n_steps}")
    print(f"  n_epochs:            {args.n_epochs}  (fixed, not dynamic)")
    print(f"  learning_rate:       {args.learning_rate}")
    print(f"  target_kl:           {args.target_kl}  (prevents late collapse)")
    print(f"  normalize_advantage: {args.normalize_advantages}")
    print(f"  eval_freq:           {args.eval_freq}")
    print(f"  eval_episodes:       {args.eval_episodes}")
    print(f"  save_dir:            {args.save_dir}")
    print("=" * 70 + "\n")

    print("Loading environment:", args.env_spec)
    try:
        env_cls = import_env_class(args.env_spec)
    except Exception as e:
        print("ERROR importing env class:", e)
        sys.exit(1)

    # Load frozen medium model as opponent for hard training
    frozen_medium_opponent = None
    if args.medium_model_path and os.path.exists(args.medium_model_path):
        print(f"Loading frozen medium model from: {args.medium_model_path}")
        try:
            import gymnasium as _gym
            _custom_objects = {
                "observation_space": _gym.spaces.Box(
                    low=0.0, high=1.0, shape=(18,), dtype=np.float32
                ),
                "action_space": _gym.spaces.Discrete(3),
            }
            _frozen_medium = PPO.load(
                args.medium_model_path, custom_objects=_custom_objects
            )
            frozen_medium_opponent = PPOBotOpponent(_frozen_medium)
            print("✅ Frozen medium model loaded. Hard will train vs medium.")
        except Exception as e:
            print(f"❌ Failed to load frozen medium model: {e}")
            print("   Aborting hard training. Hard must train against the frozen medium PPO.")
            sys.exit(1)
    else:
        print(
            f"❌ Medium model not found at: {args.medium_model_path}\n"
            "   Aborting hard training. Train medium first, then rerun hard."
        )
        sys.exit(1)

    def make_env_with_opponent(i=0):
        def _init():
            env = env_cls(opponent=frozen_medium_opponent)
            env = Monitor(env)
            if args.reward_scale != 1.0:
                env = RewardScaler(env, scale=args.reward_scale)
            return env
        _init.seed = args.seed + i
        return _init

    # Override make_vec_env to inject opponent
    if args.use_vecnormalize:
        from stable_baselines3.common.vec_env import VecNormalize as _VN
        _base = DummyVecEnv([make_env_with_opponent(i) for i in range(max(1, args.n_envs))])
        vec_env = VecMonitor(_base)
        vec_env = _VN(vec_env, norm_obs=True, norm_reward=False, clip_obs=10.0)
    else:
        _base = DummyVecEnv([make_env_with_opponent(i) for i in range(max(1, args.n_envs))])
        vec_env = VecMonitor(_base)

    eval_env_base = DummyVecEnv([make_env_with_opponent(0)])
    eval_env = VecMonitor(eval_env_base)

    if args.use_vecnormalize:
        if not isinstance(eval_env, VecNormalize):
            eval_env = VecNormalize(
                eval_env, norm_obs=True, norm_reward=False, clip_obs=10.0
            )

        def _find_attr(obj, attr):
            if hasattr(obj, attr):
                return getattr(obj, attr)
            for candidate in ["venv", "envs", "env", "wrapped_env"]:
                if hasattr(obj, candidate):
                    try:
                        found = _find_attr(getattr(obj, candidate), attr)
                        if found is not None:
                            return found
                    except Exception:
                        pass
            return None

        try:
            source_obs_rms = _find_attr(vec_env, "obs_rms")
            source_ret_rms = _find_attr(vec_env, "ret_rms")
            if source_obs_rms is not None:
                eval_env.obs_rms = source_obs_rms
            if source_ret_rms is not None and hasattr(eval_env, "ret_rms"):
                eval_env.ret_rms = source_ret_rms
            eval_env.training = False
            eval_env.norm_reward = False
        except Exception as ex:
            print(f"[warning] Failed to sync VecNormalize stats: {ex}")

    print(f"[debug] training env type: {type(vec_env)}")
    print(f"[debug] eval env type: {type(eval_env)}")

    # -------------------------
    # PPO model — all hyperparameters per SPEC.md
    # -------------------------
    ppo_kwargs = dict(
        policy=args.policy,
        env=vec_env,
        learning_rate=args.learning_rate,
        n_steps=args.n_steps,
        batch_size=args.batch_size,
        n_epochs=args.n_epochs,          # FIX: fixed at 15, not dynamic
        gamma=args.gamma,
        gae_lambda=args.gae_lambda,
        clip_range=args.clip_range,
        target_kl=args.target_kl,        # FIX: added — prevents late collapse
        ent_coef=args.ent_coef,
        vf_coef=args.vf_coef,
        normalize_advantage=args.normalize_advantages,  # FIX: True by default
        verbose=1,
        seed=args.seed,
        tensorboard_log=os.path.join(args.save_dir, "tb"),
    )

    try:
        model = PPO(**ppo_kwargs)
    except TypeError as e:
        print(f"[warning] PPO kwarg error: {e}, retrying without target_kl")
        ppo_kwargs.pop("target_kl", None)
        model = PPO(**ppo_kwargs)

    # -------------------------
    # Callbacks
    # -------------------------
    checkpoint_freq = args.checkpoint_freq // max(1, args.n_envs)
    checkpoint_cb = CheckpointCallback(
        save_freq=checkpoint_freq,
        save_path=args.save_dir,
        name_prefix="ppo_checkpoint",
    )

    eval_freq = args.eval_freq // max(1, args.n_envs)
    eval_cb = EvalCallback(
        eval_env,
        best_model_save_path=os.path.join(args.save_dir, "best"),
        log_path=os.path.join(args.save_dir, "eval_logs"),
        eval_freq=eval_freq,
        n_eval_episodes=args.eval_episodes,
        deterministic=True,
        render=False,
    )

    lr_cb = LRReduceOnValueLoss(
        model=model,
        thresh=args.lr_thresh,
        factor=args.lr_factor,
        patience=args.lr_patience,
        verbose=1,
    )

    progress_cb = ProgressCallback(check_freq=10_000)

    # -------------------------
    # Train
    # -------------------------
    print("\n🚀 Starting training...")
    print("Watch for:")
    print("  value_loss < 200 within first 100k steps")
    print("  ep_len_mean < 12 (raise cap working)")
    print("  explained_variance > 0.3 by 500k steps")
    print("  ep_rew_mean stable or rising (not declining)\n")

    t0 = time.time()
    try:
        model.learn(
            total_timesteps=args.total_timesteps,
            callback=[checkpoint_cb, eval_cb, lr_cb, progress_cb],
        )
        elapsed = time.time() - t0
        print(f"\n✅ Training finished in {elapsed/3600:.2f} hours")
    except KeyboardInterrupt:
        elapsed = time.time() - t0
        print(f"\n⚠️  Interrupted after {elapsed/3600:.2f} hours")
    finally:
        # Save to canonical path per SPEC.md
        final_path = os.path.join(args.save_dir, "ppo_hard_final.zip")
        model.save(final_path)
        print(f"✅ Final model saved to: {final_path}")
        print(f"   Best model at:        {os.path.join(args.save_dir, 'best/best_model.zip')}")

        if args.use_vecnormalize and isinstance(vec_env, VecNormalize):
            vec_env.save(os.path.join(args.save_dir, "vecnormalize.pkl"))
            print("✅ VecNormalize stats saved.")

        print("\nNext step:")
        print("  python tools/head_to_head.py --hands 500")


if __name__ == "__main__":
    main()
