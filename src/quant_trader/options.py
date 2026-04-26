from __future__ import annotations

import math
from dataclasses import dataclass


def norm_pdf(x: float) -> float:
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


def norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


@dataclass(frozen=True)
class BlackScholesInput:
    option_type: str
    spot: float
    strike: float
    rate: float
    vol: float
    time_to_expiry: float
    dividend_yield: float = 0.0


def _validate(inputs: BlackScholesInput) -> None:
    if inputs.option_type not in ("call", "put"):
        raise ValueError("option_type must be 'call' or 'put'.")
    if inputs.spot <= 0 or inputs.strike <= 0:
        raise ValueError("spot and strike must be positive.")
    if inputs.vol <= 0 or inputs.time_to_expiry <= 0:
        raise ValueError("vol and time_to_expiry must be positive.")


def d1_d2(inputs: BlackScholesInput) -> tuple[float, float]:
    _validate(inputs)
    variance = inputs.vol * math.sqrt(inputs.time_to_expiry)
    carry = inputs.rate - inputs.dividend_yield
    d1 = (math.log(inputs.spot / inputs.strike) + (carry + 0.5 * inputs.vol**2) * inputs.time_to_expiry) / variance
    return d1, d1 - variance


def price(inputs: BlackScholesInput) -> float:
    d1, d2 = d1_d2(inputs)
    discount = math.exp(-inputs.rate * inputs.time_to_expiry)
    dividend_discount = math.exp(-inputs.dividend_yield * inputs.time_to_expiry)
    if inputs.option_type == "call":
        return inputs.spot * dividend_discount * norm_cdf(d1) - inputs.strike * discount * norm_cdf(d2)
    return inputs.strike * discount * norm_cdf(-d2) - inputs.spot * dividend_discount * norm_cdf(-d1)


def greeks(inputs: BlackScholesInput) -> dict[str, float]:
    d1, d2 = d1_d2(inputs)
    discount = math.exp(-inputs.rate * inputs.time_to_expiry)
    dividend_discount = math.exp(-inputs.dividend_yield * inputs.time_to_expiry)
    sqrt_t = math.sqrt(inputs.time_to_expiry)
    pdf = norm_pdf(d1)

    if inputs.option_type == "call":
        delta = dividend_discount * norm_cdf(d1)
        theta = (
            -(inputs.spot * dividend_discount * pdf * inputs.vol) / (2.0 * sqrt_t)
            - inputs.rate * inputs.strike * discount * norm_cdf(d2)
            + inputs.dividend_yield * inputs.spot * dividend_discount * norm_cdf(d1)
        )
        rho = inputs.strike * inputs.time_to_expiry * discount * norm_cdf(d2)
    else:
        delta = dividend_discount * (norm_cdf(d1) - 1.0)
        theta = (
            -(inputs.spot * dividend_discount * pdf * inputs.vol) / (2.0 * sqrt_t)
            + inputs.rate * inputs.strike * discount * norm_cdf(-d2)
            - inputs.dividend_yield * inputs.spot * dividend_discount * norm_cdf(-d1)
        )
        rho = -inputs.strike * inputs.time_to_expiry * discount * norm_cdf(-d2)

    gamma = dividend_discount * pdf / (inputs.spot * inputs.vol * sqrt_t)
    vega = inputs.spot * dividend_discount * pdf * sqrt_t

    return {
        "price": price(inputs),
        "delta": delta,
        "gamma": gamma,
        "theta_per_year": theta,
        "theta_per_day": theta / 365.0,
        "vega_per_1_vol": vega,
        "vega_per_1pct_vol": vega / 100.0,
        "rho_per_1_rate": rho,
        "rho_per_1bp": rho / 10000.0,
    }


def finite_difference_greeks(inputs: BlackScholesInput, bump: float = 1e-4) -> dict[str, float]:
    base = price(inputs)
    spot_up = price(_replace(inputs, spot=inputs.spot + bump * inputs.spot))
    spot_down = price(_replace(inputs, spot=inputs.spot - bump * inputs.spot))
    vol_up = price(_replace(inputs, vol=inputs.vol + bump))
    vol_down = price(_replace(inputs, vol=max(inputs.vol - bump, 1e-8)))
    rate_up = price(_replace(inputs, rate=inputs.rate + bump))
    rate_down = price(_replace(inputs, rate=inputs.rate - bump))
    time_down = price(_replace(inputs, time_to_expiry=max(inputs.time_to_expiry - 1.0 / 365.0, 1e-8)))

    spot_bump = bump * inputs.spot
    return {
        "delta": (spot_up - spot_down) / (2.0 * spot_bump),
        "gamma": (spot_up - 2.0 * base + spot_down) / (spot_bump**2),
        "vega_per_1_vol": (vol_up - vol_down) / (2.0 * bump),
        "rho_per_1_rate": (rate_up - rate_down) / (2.0 * bump),
        "theta_per_day": time_down - base,
    }


def option_surface(
    base: BlackScholesInput,
    spot_multipliers: list[float],
    vols: list[float],
) -> list[dict[str, float | str]]:
    rows: list[dict[str, float | str]] = []
    for spot_mult in spot_multipliers:
        for vol in vols:
            scenario = _replace(base, spot=base.spot * spot_mult, vol=vol)
            g = greeks(scenario)
            rows.append(
                {
                    "option_type": base.option_type,
                    "spot": round(scenario.spot, 4),
                    "strike": scenario.strike,
                    "vol": vol,
                    "time_to_expiry": scenario.time_to_expiry,
                    "price": round(g["price"], 6),
                    "delta": round(g["delta"], 6),
                    "gamma": round(g["gamma"], 6),
                    "theta_per_day": round(g["theta_per_day"], 6),
                    "vega_per_1pct_vol": round(g["vega_per_1pct_vol"], 6),
                }
            )
    return rows


def _replace(inputs: BlackScholesInput, **updates: float | str) -> BlackScholesInput:
    payload = inputs.__dict__.copy()
    payload.update(updates)
    return BlackScholesInput(**payload)
