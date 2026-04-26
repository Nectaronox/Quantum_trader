from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BondInput:
    face: float
    coupon_rate: float
    yield_to_maturity: float
    years_to_maturity: float
    payments_per_year: int = 2


def cashflows(bond: BondInput) -> list[tuple[int, float]]:
    periods = int(round(bond.years_to_maturity * bond.payments_per_year))
    coupon = bond.face * bond.coupon_rate / bond.payments_per_year
    flows = [(period, coupon) for period in range(1, periods + 1)]
    if flows:
        period, amount = flows[-1]
        flows[-1] = (period, amount + bond.face)
    return flows


def price(bond: BondInput) -> float:
    periodic_yield = bond.yield_to_maturity / bond.payments_per_year
    return sum(amount / ((1.0 + periodic_yield) ** period) for period, amount in cashflows(bond))


def duration_convexity(bond: BondInput) -> dict[str, float]:
    periodic_yield = bond.yield_to_maturity / bond.payments_per_year
    px = price(bond)
    if px <= 0:
        raise ValueError("Bond price must be positive.")
    weighted_time = 0.0
    convexity_sum = 0.0
    for period, amount in cashflows(bond):
        pv = amount / ((1.0 + periodic_yield) ** period)
        time_years = period / bond.payments_per_year
        weighted_time += time_years * pv
        convexity_sum += pv * period * (period + 1)
    macaulay = weighted_time / px
    modified = macaulay / (1.0 + periodic_yield)
    convexity = convexity_sum / (px * (bond.payments_per_year**2) * ((1.0 + periodic_yield) ** 2))
    dv01 = modified * px * 0.0001
    return {
        "price": px,
        "macaulay_duration": macaulay,
        "modified_duration": modified,
        "convexity": convexity,
        "dv01": dv01,
    }


def rate_shock_table(bond: BondInput, shocks_bps: list[float]) -> list[dict[str, float]]:
    base = duration_convexity(bond)
    rows: list[dict[str, float]] = []
    for shock_bps in shocks_bps:
        dy = shock_bps / 10000.0
        approx_pnl = -base["modified_duration"] * base["price"] * dy + 0.5 * base["convexity"] * base["price"] * dy * dy
        shocked = BondInput(
            face=bond.face,
            coupon_rate=bond.coupon_rate,
            yield_to_maturity=bond.yield_to_maturity + dy,
            years_to_maturity=bond.years_to_maturity,
            payments_per_year=bond.payments_per_year,
        )
        exact_pnl = price(shocked) - base["price"]
        rows.append(
            {
                "shock_bps": shock_bps,
                "base_price": round(base["price"], 6),
                "approx_pnl": round(approx_pnl, 6),
                "exact_pnl": round(exact_pnl, 6),
            }
        )
    return rows
