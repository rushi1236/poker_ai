import pytest
from src.run_simulation import Simulator

def test_run():
    sim = Simulator(["Alice","Bob"], num_games=1)
    results = sim.run()
    assert len(results) == 1
    assert all(p in results[0] for p in ["Alice","Bob"])
