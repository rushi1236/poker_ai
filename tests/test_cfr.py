import pytest
from src.cfr import CFR

def test_cfr_strategy():
    cfr = CFR(iterations=10)
    strategy = cfr.get_strategy()
    assert all(a in strategy for a in ["fold", "bet"])
