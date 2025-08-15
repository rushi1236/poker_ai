import pytest
from src.ml_bot import MLBot
from src.encode import Encoder
import joblib

def test_decide_action(tmp_path):
    model_file = tmp_path / "ml_bot.pkl"
    from sklearn.dummy import DummyClassifier

    dummy = DummyClassifier(strategy="most_frequent")
    dummy.fit([[0]*15], [0])
    joblib.dump(dummy, model_file)

    bot = MLBot("Alice", model_file=str(model_file))
    bot.hand = ["A♠", "A♦"]
    action = bot.decide_action(["2♣", "3♦", "5♥"], 1)
    assert action in ["fold", "bet"]
