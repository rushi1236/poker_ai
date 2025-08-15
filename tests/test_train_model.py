import pytest
import pandas as pd
import tempfile
from src.train_model import Trainer

def test_load_data():
    df = pd.DataFrame({
        "hand": [["A♠","K♦"]],
        "community": [["2♣","3♦","5♥"]],
        "num_opponents": [1],
        "action": ["fold"]
    })
    tmp = tempfile.NamedTemporaryFile(suffix=".csv", delete=False)
    df.to_csv(tmp.name, index=False)

    trainer = Trainer(dataset_csv=tmp.name)
    X, y = trainer.load_data()
    assert len(X) == 1
    assert len(y) == 1
