from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

from .stats import annualized_sharpe, excess_kurtosis, max_drawdown, mean, skewness


@dataclass(frozen=True)
class BacktestResult:
    name: str
    sharpe: float
    mean_return: float
    max_drawdown: float
    skew: float
    excess_kurtosis: float
    turnover: float
    observations: int

    def to_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()


def generate_random_market(
    periods: int = 1000,
    features: int = 100,
    seed: int = 7,
) -> tuple[list[float], list[list[float]]]:
    rng = random.Random(seed)
    returns = [rng.gauss(0.0002, 0.01) for _ in range(periods)]
    feature_matrix = [[rng.gauss(0.0, 1.0) for _ in range(features)] for _ in range(periods)]
    return returns, feature_matrix


def signal_from_feature(feature: list[float]) -> list[int]:
    signals = [0]
    for value in feature[:-1]:
        signals.append(1 if value >= 0 else -1)
    return signals


def strategy_returns(returns: list[float], feature: list[float], cost_bps: float = 1.0) -> tuple[list[float], float]:
    signals = signal_from_feature(feature)
    cost = cost_bps / 10000.0
    out: list[float] = []
    changes = 0
    prev = 0
    for r, signal in zip(returns, signals):
        if signal != prev:
            changes += abs(signal - prev)
        out.append(signal * r - cost * abs(signal - prev))
        prev = signal
    turnover = changes / max(len(returns), 1)
    return out, turnover


def evaluate(name: str, returns: list[float], turnover: float) -> BacktestResult:
    return BacktestResult(
        name=name,
        sharpe=annualized_sharpe(returns),
        mean_return=mean(returns),
        max_drawdown=max_drawdown(returns),
        skew=skewness(returns),
        excess_kurtosis=excess_kurtosis(returns),
        turnover=turnover,
        observations=len(returns),
    )


def select_best_in_sample(
    returns: list[float],
    feature_matrix: list[list[float]],
    train_end: int,
    cost_bps: float = 1.0,
) -> tuple[int, list[dict[str, Any]]]:
    trials: list[dict[str, Any]] = []
    best_idx = 0
    best_sharpe = float("-inf")
    feature_count = len(feature_matrix[0])
    for idx in range(feature_count):
        feature = [row[idx] for row in feature_matrix]
        strat, turnover = strategy_returns(returns[:train_end], feature[:train_end], cost_bps=cost_bps)
        result = evaluate(f"feature_{idx}", strat, turnover)
        trials.append({"feature": idx, "sample": "in_sample", **result.to_dict()})
        if result.sharpe > best_sharpe:
            best_idx = idx
            best_sharpe = result.sharpe
    return best_idx, trials


def holdout_experiment(
    periods: int = 1000,
    features: int = 100,
    train_fraction: float = 0.6,
    seed: int = 7,
    cost_bps: float = 1.0,
) -> tuple[list[BacktestResult], list[dict[str, Any]]]:
    returns, feature_matrix = generate_random_market(periods=periods, features=features, seed=seed)
    train_end = int(periods * train_fraction)
    best_idx, trials = select_best_in_sample(returns, feature_matrix, train_end, cost_bps=cost_bps)
    best_feature = [row[best_idx] for row in feature_matrix]

    is_returns, is_turnover = strategy_returns(returns[:train_end], best_feature[:train_end], cost_bps=cost_bps)
    oos_returns, oos_turnover = strategy_returns(returns[train_end:], best_feature[train_end:], cost_bps=cost_bps)
    results = [
        evaluate(f"best_feature_{best_idx}_IS", is_returns, is_turnover),
        evaluate(f"best_feature_{best_idx}_OOS", oos_returns, oos_turnover),
    ]
    trials.append({"feature": best_idx, "sample": "selected_holdout", **results[1].to_dict()})
    return results, trials


def walk_forward_experiment(
    periods: int = 1000,
    features: int = 100,
    train_window: int = 252,
    test_window: int = 63,
    seed: int = 7,
    cost_bps: float = 1.0,
) -> tuple[BacktestResult, list[dict[str, Any]]]:
    returns, feature_matrix = generate_random_market(periods=periods, features=features, seed=seed)
    oos: list[float] = []
    turnover_sum = 0.0
    windows = 0
    logs: list[dict[str, Any]] = []
    start = 0
    while start + train_window + test_window <= periods:
        train_end = start + train_window
        test_end = train_end + test_window
        best_idx, trials = select_best_in_sample(
            returns[start:train_end],
            feature_matrix[start:train_end],
            train_window,
            cost_bps=cost_bps,
        )
        for trial in trials:
            trial["window_start"] = start
            trial["window_train_end"] = train_end
            logs.append(trial)
        feature = [row[best_idx] for row in feature_matrix[train_end:test_end]]
        strat, turnover = strategy_returns(returns[train_end:test_end], feature, cost_bps=cost_bps)
        oos.extend(strat)
        turnover_sum += turnover
        windows += 1
        logs.append({"window_start": start, "selected_feature": best_idx, "sample": "walk_forward_oos"})
        start += test_window
    result = evaluate("walk_forward_OOS", oos, turnover_sum / max(windows, 1))
    return result, logs


def purged_embargo_split(
    n: int,
    test_start: int,
    test_end: int,
    purge: int = 5,
    embargo: int = 5,
) -> dict[str, list[int]]:
    if not (0 <= test_start < test_end <= n):
        raise ValueError("Expected 0 <= test_start < test_end <= n.")
    excluded_start = max(0, test_start - purge)
    excluded_end = min(n, test_end + embargo)
    train = [idx for idx in range(n) if idx < excluded_start or idx >= excluded_end]
    test = list(range(test_start, test_end))
    return {"train": train, "test": test}
