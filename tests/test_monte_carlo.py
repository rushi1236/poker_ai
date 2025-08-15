import pytest
from src.monte_carlo import MonteCarlo

def test_simulate():
    mc = MonteCarlo(num_simulations=10)
    win_rate = mc.simulate(["A♠", "A♦"], ["2♣", "3♦", "5♥"], 1)
    assert 0.0 <= win_rate <= 1.0
