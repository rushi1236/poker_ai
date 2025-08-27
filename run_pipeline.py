#!/usr/bin/env python3
"""
run_pipeline.py
----------------
End-to-end pipeline for poker bot:
1. Simulate games for dataset
2. Train supervised ML bot
3. Train RL bot (from CFR or RuleBot)
4. Save models and optionally generate visualizations
"""

import os
import random

# Ensure src is on PYTHONPATH
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from deck import Deck
from engine import Engine
from collect_data import DataCollector
from train_model import Trainer
from rl_train import play_one_hand  # adjust name if needed
from rl_bot import RLBot
from rule_bot import RuleBot

def run_dataset_generation():
    print("=== Step 1: Generating Dataset ===")
    collector = DataCollector(player_names=["Alice","Bob"], num_games=100)
    collector.generate_dataset()
    collector.save_csv("dataset.csv")
    print("Dataset saved to dataset.csv")

def run_ml_training():
    print("=== Step 2: Training ML Bot ===")
    trainer = Trainer(dataset_csv="dataset.csv")
    model = trainer.train()
    trainer.save_model("ml_bot.pkl")
    print("ML model saved to ml_bot.pkl")

def run_rl_training(episodes=100):
    print("=== Step 3: Training RL Bot ===")
    rl = RLBot(epsilon=0.1, alpha=0.3, gamma=0.95)
    opponent = RuleBot("Opponent")
    for ep in range(episodes):
        reward = play_one_hand(rl, opponent)
        # RL observe function here (if implemented)
    # Save Q-table
    rl.save("rl_qtable.pkl")
    print("RL Q-table saved to rl_qtable.pkl")

def main():
    random.seed(42)
    run_dataset_generation()
    run_ml_training()
    run_rl_training(episodes=50)
    print("=== Pipeline Completed ===")

if __name__ == "__main__":
    main()


