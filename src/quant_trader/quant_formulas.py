from __future__ import annotations

import math
from typing import Iterable

from .stats import mean, stdev


def simple_returns(prices: Iterable[float]) -> list[float]:
    prices = list(prices)
    return [prices[i] / prices[i - 1] - 1.0 for i in range(1, len(prices)) if prices[i - 1] > 0]


def log_returns(prices: Iterable[float]) -> list[float]:
    prices = list(prices)
    return [math.log(prices[i] / prices[i - 1]) for i in range(1, len(prices)) if prices[i - 1] > 0 and prices[i] > 0]


def volatility_target_weight(realized_vol: float, target_vol: float = 0.10, max_leverage: float = 1.5) -> float:
    if realized_vol <= 0 or not math.isfinite(realized_vol):
        return 0.0
    return max(0.0, min(max_leverage, target_vol / realized_vol))


def kelly_fraction(expected_return: float, variance: float, cap: float = 0.25) -> float:
    if variance <= 0 or not math.isfinite(variance):
        return 0.0
    raw = expected_return / variance
    return max(-cap, min(cap, raw))


def inverse_volatility_weights(vols: dict[str, float]) -> dict[str, float]:
    inv = {symbol: 1.0 / vol for symbol, vol in vols.items() if vol > 0 and math.isfinite(vol)}
    total = sum(inv.values())
    if total <= 0:
        return {symbol: 0.0 for symbol in vols}
    return {symbol: weight / total for symbol, weight in inv.items()}


def time_series_momentum(prices: list[float], lookback: int = 63) -> int:
    if len(prices) <= lookback or prices[-lookback - 1] <= 0:
        return 0
    momentum = prices[-1] / prices[-lookback - 1] - 1.0
    if momentum > 0:
        return 1
    if momentum < 0:
        return -1
    return 0


def zscore_spread(spread: Iterable[float], window: int = 60) -> float:
    values = list(spread)[-window:]
    if len(values) < 5:
        return 0.0
    sigma = stdev(values)
    if sigma == 0 or not math.isfinite(sigma):
        return 0.0
    return (values[-1] - mean(values)) / sigma


def value_at_risk(returns: Iterable[float], alpha: float = 0.05) -> float:
    values = sorted(returns)
    if not values:
        return 0.0
    index = max(0, min(len(values) - 1, int(alpha * len(values))))
    return values[index]


def expected_shortfall(returns: Iterable[float], alpha: float = 0.05) -> float:
    values = sorted(returns)
    if not values:
        return 0.0
    cutoff = max(1, int(alpha * len(values)))
    return mean(values[:cutoff])


def information_coefficient(signal: Iterable[float], future_return: Iterable[float]) -> float:
    x = list(signal)
    y = list(future_return)
    n = min(len(x), len(y))
    if n < 3:
        return 0.0
    x = x[:n]
    y = y[:n]
    mx = mean(x)
    my = mean(y)
    sx = stdev(x)
    sy = stdev(y)
    if sx == 0 or sy == 0 or not math.isfinite(sx) or not math.isfinite(sy):
        return 0.0
    cov = sum((a - mx) * (b - my) for a, b in zip(x, y)) / (n - 1)
    return cov / (sx * sy)


def market_impact_square_root(order_notional: float, average_daily_value: float, daily_vol: float, impact_coefficient: float = 0.10) -> float:
    if average_daily_value <= 0 or daily_vol <= 0:
        return 0.0
    participation = max(order_notional / average_daily_value, 0.0)
    return impact_coefficient * daily_vol * math.sqrt(participation)
