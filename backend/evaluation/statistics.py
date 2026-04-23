from __future__ import annotations

import math
from statistics import NormalDist, mean, pstdev


_NORMAL = NormalDist()


def confidence_interval(p: float, n: int) -> tuple[float, float]:
    if n <= 0:
        return 0.0, 0.0
    z = 1.96
    margin = z * math.sqrt(max(p * (1 - p), 0.0) / n)
    return max(0.0, p - margin), min(1.0, p + margin)


def p_value_vs_coinflip(p: float, n: int, baseline: float = 0.5) -> float:
    if n <= 0:
        return 1.0
    variance = max(baseline * (1 - baseline), 1e-9)
    z = (p - baseline) / math.sqrt(variance / n)
    return max(0.0, min(1.0, 2.0 * (1.0 - _NORMAL.cdf(abs(z)))))


def cohen_h(p1: float, p2: float) -> float:
    p1 = min(max(p1, 1e-9), 1 - 1e-9)
    p2 = min(max(p2, 1e-9), 1 - 1e-9)
    return 2.0 * (math.asin(math.sqrt(p1)) - math.asin(math.sqrt(p2)))


def mean_std(values) -> tuple[float, float]:
    values = list(values)
    if not values:
        return 0.0, 0.0
    return mean(values), pstdev(values) if len(values) > 1 else 0.0

