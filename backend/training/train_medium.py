# backend/training/train_medium.py
"""
PPO Training Script
KEY FIXES: 
1. normalize_advantage=True (stabilizes policy gradients)
2. Better progress tracking (shows value loss improvement)
3. 1M timesteps with canonical model/checkpoint paths

Expected results:
- Value loss: ~100 (was 910,000)
- Episode length: 4-6 actions
- Training time: 2-3 hours on dual-core CPU
"""
import os
import time
from pathlib import Path
import gymnasium as gym
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv
from stable_baselines3.common.callbacks import CheckpointCallback, EvalCallback, BaseCallback
from stable_baselines3.common.monitor import Monitor
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from core.poker_env import PokerEnv
except ImportError:
    from backend.core.poker_env import PokerEnv

try:
    from bots.easy_bot import EasyBot
except ImportError:
    from backend.bots.easy_bot import EasyBot


# ============================================================
# Opponent classes for PokerEnv
# These replace the hardcoded internal heuristic.
# train_medium uses EasyBotOpponent so medium trains vs easy.
# ============================================================
class EasyBotOpponent:
    """
    Wraps EasyBot for use as PokerEnv opponent.
    Implements the respond(env) -> int interface.
    Called by PokerEnv._opponent_response when opponent is set.
    """

    def __init__(self):
        self._bot = EasyBot(name="easy_opponent")

    def respond(self, env) -> int:
        """
        Build a game_state dict from env internals, call EasyBot.decide_action,
        map the string result back to 0/1/2.
        """
        stage_names = {0: "preflop", 1: "flop", 2: "turn", 3: "river"}
        game_state = {
            "hands": {"easy_opponent": env.opponent_hole},
            "community_cards": [c for c in env.board if c],
            "pot": env.pot,
            "current_bet": env.current_bet,
            "chips": {"easy_opponent": env.opponent_stack},
            "betting_round": stage_names.get(env.stage, "preflop"),
            "big_blind": 20,
            "players": [
                {
                    "name": "easy_opponent",
                    "current_bet": getattr(env, "opponent_current_bet", 0),
                }
            ],
        }
        try:
            decision = self._bot.decide_action(game_state, "easy_opponent")
            action_str = decision.get("action", "fold")
        except Exception:
            action_str = "fold"

        if action_str == "fold":
            return 0
        elif action_str in ("call", "check"):
            return 1
        else:
            return 2


class EnhancedProgressCallback(BaseCallback):
    """
    Enhanced callback to track value loss improvement
    """
    def __init__(self, total_timesteps: int, check_freq: int = 2000, verbose: int = 1):
        super().__init__(verbose)
        self.total_timesteps = total_timesteps
        self.check_freq = check_freq
        self.start_time = time.time()
        self.episode_rewards = []
        self.episode_lengths = []
        self.value_losses = []
        
    def _on_rollout_end(self) -> None:
        if len(self.model.ep_info_buffer) > 0:
            self.episode_rewards = [ep_info["r"] for ep_info in self.model.ep_info_buffer]
            self.episode_lengths = [ep_info["l"] for ep_info in self.model.ep_info_buffer]
        
    def _on_step(self) -> bool:
        if self.n_calls % self.check_freq == 0:
            elapsed = time.time() - self.start_time
            timesteps = self.num_timesteps
            rate = timesteps / elapsed if elapsed > 0 else 0
            
            # Get metrics
            avg_ep_len = np.mean(self.episode_lengths) if self.episode_lengths else 0
            avg_ep_rew = np.mean(self.episode_rewards) if self.episode_rewards else 0
            
            # ============================================================================
            # CRITICAL: Track value loss to verify fix is working
            # Should see this drop from ~900,000 → ~100 during training
            # ============================================================================
            value_loss = self.logger.name_to_value.get('train/value_loss', 0)
            policy_loss = self.logger.name_to_value.get('train/policy_gradient_loss', 0)
            
            # ETA
            remaining = max(0, self.total_timesteps - timesteps)
            eta_seconds = remaining / rate if rate > 0 else 0
            eta_hours = eta_seconds / 3600
            
            print(f"\n{'='*70}")
            print(f"🎮 TRAINING PROGRESS - FIXED VERSION")
            print(f"{'='*70}")
            print(
                f"Timesteps:       {timesteps:,} / {self.total_timesteps:,} "
                f"({100 * timesteps / max(1, self.total_timesteps):.1f}%)"
            )
            print(f"Episode Length:  {avg_ep_len:.1f} actions/hand")
            print(f"Episode Reward:  {avg_ep_rew:+.2f} (scaled)")
            print(f"Value Loss:      {value_loss:.2f}  ← Should be <200 (was 910,000)")
            print(f"Policy Loss:     {policy_loss:.6f}")
            print(f"Training Rate:   {rate:.1f} steps/sec")
            print(f"Time Elapsed:    {elapsed/3600:.2f} hours")
            print(f"ETA:             {eta_hours:.2f} hours")
            
            # Diagnostic feedback
            if timesteps > 50000:
                if value_loss > 10000:
                    print(f"\n⚠️  Value loss still high - fix may not be working")
                elif value_loss < 500:
                    print(f"\n✅ Value loss improving - fix is working!")
            
            print(f"{'='*70}")
            
        return True


def make_env():
    """Create monitored environment with EasyBot opponent"""
    env = PokerEnv(opponent=EasyBotOpponent())
    env = Monitor(env)
    return env


def train_ppo(
    total_timesteps=1000000,
    checkpoint_freq=100000,
    resume_from=None,
    save_dir="data/models/medium",
):
    """
    Train PPO with fixes applied
    
    FIXES:
    1. Rewards scaled by 0.01 in environment
    2. normalize_advantage=True in PPO config
    3. Better logging to track improvement
    """
    
    print("\n" + "="*70)
    print("🎮 PPO TRAINING - FIXED VERSION")
    print("="*70)
    print(f"Total timesteps:        {total_timesteps:,}")
    print(f"Expected training time: 2-3 hours")
    print(f"\n🔧 FIXES APPLIED:")
    print(f"  ✅ Reward scaling (×0.01)")
    print(f"  ✅ Advantage normalization")
    print(f"  ✅ Enhanced progress tracking")
    print("="*70)
    
    save_dir = Path(save_dir)
    checkpoints_dir = save_dir / "checkpoints"
    best_dir = save_dir / "best"
    eval_logs_dir = save_dir / "eval_logs"
    tb_dir = save_dir / "tb"
    final_model_path = save_dir / "ppo_medium_final.zip"

    # Create environments
    print("\n📦 Creating environments...")
    env = DummyVecEnv([make_env])
    eval_env = DummyVecEnv([make_env])
    
    # Load or create model
    if resume_from and os.path.exists(resume_from):
        print(f"\n🔄 Resuming from: {resume_from}")
        model = PPO.load(resume_from, env=env)
    else:
        print("\n🆕 Creating PPO model with fixes...")
        model = PPO(
            "MlpPolicy",
            env,
            learning_rate=0.0003,
            n_steps=2048,
            batch_size=64,
            n_epochs=10,
            gamma=0.99,
            gae_lambda=0.95,
            clip_range=0.2,
            clip_range_vf=None,
            # ============================================================================
            # CRITICAL FIX: Enable advantage normalization
            # This stabilizes policy gradients when advantages vary widely
            # Without this: advantages range [-1000, +30000] → PPO clipping broken
            # With this: advantages normalized to mean=0, std=1 → PPO works properly
            # ============================================================================
            normalize_advantage=True,
            ent_coef=0.01,
            vf_coef=0.5,
            max_grad_norm=0.5,
            use_sde=False,
            sde_sample_freq=-1,
            target_kl=None,
            tensorboard_log=str(tb_dir),
            verbose=1,
            device='cpu',
        )
        print("✅ Model created with normalize_advantage=True")
    
    # Callbacks
    checkpoint_callback = CheckpointCallback(
        save_freq=checkpoint_freq,
        save_path=str(checkpoints_dir),
        name_prefix="ppo_medium_checkpoint",
        save_replay_buffer=False,
        save_vecnormalize=False,
    )
    
    eval_callback = EvalCallback(
        eval_env,
        best_model_save_path=str(best_dir),
        log_path=str(eval_logs_dir),
        eval_freq=50000,
        deterministic=True,
        render=False,
        n_eval_episodes=10,
        verbose=1
    )
    
    progress_callback = EnhancedProgressCallback(
        total_timesteps=total_timesteps,
        check_freq=2000,
    )
    
    # Start training
    print("\n" + "="*70)
    print("🚀 STARTING TRAINING")
    print("="*70)
    print(f"⏰ Start time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("\nWhat to watch:")
    print("  • Value loss should DROP from ~900K → ~100 in first 100K steps")
    print("  • Episode rewards should be 5-15 (scaled, not 500-1500)")
    print("  • Episode length will be 4-6 actions (efficient aggressive play)")
    print("\n💡 This is the FIX - watch value loss improve!")
    print("="*70 + "\n")
    
    start_time = time.time()
    
    try:
        model.learn(
            total_timesteps=total_timesteps,
            callback=[checkpoint_callback, eval_callback, progress_callback],
            progress_bar=True,
            reset_num_timesteps=False if resume_from else True
        )
        
        elapsed = time.time() - start_time
        
        print("\n" + "="*70)
        print("✅ TRAINING COMPLETED!")
        print("="*70)
        print(f"⏰ Total time:     {elapsed/3600:.2f} hours")
        print(f"💾 Saving model:   {final_model_path}")
        
        model.save(str(final_model_path))
        
        print("\n📊 Training Summary:")
        print(f"  • Total timesteps:   {total_timesteps:,}")
        print(f"  • Checkpoints saved: {total_timesteps // checkpoint_freq}")
        print(f"  • Final model:       {final_model_path}")
        print(f"  • Best model:        {best_dir / 'best_model.zip'}")
        
        # Quick validation
        print("\n🧪 Running validation...")
        obs = env.reset()
        total_reward = 0
        episodes = 0
        
        for _ in range(100):
            action, _ = model.predict(obs, deterministic=True)
            obs, reward, done, info = env.step(action)
            total_reward += reward[0]
            if done[0]:
                episodes += 1
                obs = env.reset()
        
        avg_reward = total_reward / episodes if episodes > 0 else 0
        print(f"  ✅ Average reward: {avg_reward:+.2f} (scaled)")
        print(f"  ✅ Episodes played: {episodes}")
        
        if avg_reward > 5:
            print("\n🎉 Bot is winning! Fix successful!")
        
        print("\n" + "="*70)
        print("✅ PPO TRAINING COMPLETE - READY FOR CFR!")
        print("Next: Train CFR tonight (3-5M iterations)")
        print("="*70)
        
        return True
        
    except KeyboardInterrupt:
        elapsed = time.time() - start_time
        print("\n\n" + "="*70)
        print("⚠️  TRAINING INTERRUPTED")
        print("="*70)
        print(f"⏰ Trained for:      {elapsed/3600:.2f} hours")
        print(f"📈 Progress:         {model.num_timesteps:,} / 1,000,000 steps")
        print(f"\n🔄 Resume with:")
        print(f"   python train_medium.py --resume")
        print("="*70)
        return False
        
    except Exception as e:
        print(f"\n\n❌ Training failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        env.close()
        eval_env.close()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Train fixed PPO poker bot")
    parser.add_argument("--total-timesteps", "--timesteps", dest="total_timesteps", type=int, default=1000000)
    parser.add_argument("--checkpoint-freq", type=int, default=100000)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--resume-from", type=str)
    parser.add_argument(
        "--save-dir",
        type=str,
        default="data/models/medium",
        help="Canonical output directory for medium PPO artifacts.",
    )
    
    args = parser.parse_args()

    save_dir = Path(args.save_dir)
    checkpoints_dir = save_dir / "checkpoints"
    best_dir = save_dir / "best"
    eval_logs_dir = save_dir / "eval_logs"
    tb_dir = save_dir / "tb"
    
    # Find latest checkpoint
    resume_path = None
    if args.resume:
        if checkpoints_dir.exists():
            checkpoints = [
                f.name for f in checkpoints_dir.iterdir()
                if f.name.startswith("ppo_medium_checkpoint_") and f.suffix == ".zip"
            ]
            if checkpoints:
                latest = max(
                    checkpoints,
                    key=lambda x: os.path.getctime(checkpoints_dir / x),
                )
                resume_path = str(checkpoints_dir / latest)
                print(f"\n🔄 Found checkpoint: {resume_path}")
    elif args.resume_from:
        resume_path = args.resume_from
    
    # Create directories
    for directory in [save_dir, checkpoints_dir, best_dir, eval_logs_dir, tb_dir]:
        os.makedirs(directory, exist_ok=True)
    
    # Train
    success = train_ppo(
        total_timesteps=args.total_timesteps,
        checkpoint_freq=args.checkpoint_freq,
        resume_from=resume_path,
        save_dir=str(save_dir),
    )
    
    sys.exit(0 if success else 1)
