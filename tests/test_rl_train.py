import pytest
from src.rl_bot import RLBot
from src.rl_train import train_rl_bot

def test_train_runs(tmp_path):
    model_path = tmp_path / "q_table.pkl"
    # Train the RLBot for a tiny number of episodes
    train_rl_bot(episodes=10, save_path=model_path)
    
    # Load the bot and test a sample decision
    bot = RLBot.load(model_path)
    bot.hand = ["K♠", "Q♠"]
    # Provide 3 community cards to ensure evaluate_hand works
    action = bot.decide_action(["2♦", "7♥", "9♣"], num_opponents=2)
    assert action in ["fold", "call", "raise"]

