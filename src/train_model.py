# src/train_model.py
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
import joblib
from encode import Encoder

class Trainer:
    """
    Train a supervised ML model for poker action prediction.
    """
    def __init__(self, dataset_csv="dataset.csv"):
        self.dataset_csv = dataset_csv
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)

    def load_data(self):
        df = pd.read_csv(self.dataset_csv)
        X = [
            Encoder.encode_hand(
                row["hand"].strip("[]").replace("'", "").split(", "),
                row["community"].strip("[]").replace("'", "").split(", "),
                int(row["num_opponents"])
            )
            for _, row in df.iterrows()
        ]
        y = df["action"].map({"fold":0, "bet":1}).values
        return X, y

    def train(self):
        X, y = self.load_data()
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        self.model.fit(X_train, y_train)
        print("Training accuracy:", self.model.score(X_test, y_test))
        return self.model

    def save_model(self, filename="ml_bot.pkl"):
        joblib.dump(self.model, filename)
