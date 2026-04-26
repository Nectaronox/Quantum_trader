from __future__ import annotations

import math
from typing import Iterable


def mean(values: Iterable[float]) -> float:
    values = list(values)
    if not values:
        return math.nan
    return sum(values) / len(values)


def stdev(values: Iterable[float], sample: bool = True) -> float:
    values = list(values)
    if len(values) < 2:
        return math.nan
    mu = mean(values)
    denom = len(values) - 1 if sample else len(values)
    return math.sqrt(sum((x - mu) ** 2 for x in values) / denom)


def zscore(value: float, history: Iterable[float]) -> float:
    history = [x for x in history if math.isfinite(x)]
    sigma = stdev(history)
    if not history or not math.isfinite(sigma) or sigma == 0:
        return math.nan
    return (value - mean(history)) / sigma


def annualized_sharpe(returns: Iterable[float], periods_per_year: int = 252) -> float:
    returns = list(returns)
    sigma = stdev(returns)
    if not returns or not math.isfinite(sigma) or sigma == 0:
        return 0.0
    return mean(returns) / sigma * math.sqrt(periods_per_year)


def max_drawdown(returns: Iterable[float]) -> float:
    equity = 1.0
    peak = 1.0
    worst = 0.0
    for r in returns:
        equity *= 1.0 + r
        peak = max(peak, equity)
        worst = min(worst, equity / peak - 1.0)
    return worst


def skewness(values: Iterable[float]) -> float:
    values = list(values)
    sigma = stdev(values, sample=False)
    if len(values) < 3 or sigma == 0 or not math.isfinite(sigma):
        return 0.0
    mu = mean(values)
    return sum(((x - mu) / sigma) ** 3 for x in values) / len(values)


def excess_kurtosis(values: Iterable[float]) -> float:
    values = list(values)
    sigma = stdev(values, sample=False)
    if len(values) < 4 or sigma == 0 or not math.isfinite(sigma):
        return 0.0
    mu = mean(values)
    return sum(((x - mu) / sigma) ** 4 for x in values) / len(values) - 3.0
