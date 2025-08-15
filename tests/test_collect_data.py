import pytest
from src.collect_data import DataCollector

def test_generate_dataset():
    collector = DataCollector(["Alice", "Bob"], num_games=1)
    data = collector.generate_dataset()
    assert len(data) > 0
