# src/ml_bot.py
import joblib
from encode import Encoder

class MLBot:
    """
    ML-based poker bot: loads trained model and predicts action.
    """
    def __init__(self, name: str, model_file="ml_bot.pkl"):
        self.name = name
        self.model = joblib.load(model_file)
        self.hand = []

    def decide_action(self, community, num_opponents: int):
        features = Encoder.encode_hand(self.hand, community, num_opponents)
        pred = self.model.predict([features])[0]
        return "fold" if pred == 0 else "bet"
