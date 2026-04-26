from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class DCFInputs:
    base_revenue: float
    revenue_growth: float
    ebit_margin: float
    tax_rate: float
    reinvestment_rate: float
    wacc: float
    terminal_growth: float
    cash: float
    debt: float
    shares: float
    years: int = 5


def run_dcf(inputs: DCFInputs) -> dict[str, Any]:
    if inputs.wacc <= inputs.terminal_growth:
        raise ValueError("WACC must be greater than terminal growth.")
    if inputs.shares <= 0:
        raise ValueError("shares must be positive.")

    rows: list[dict[str, float]] = []
    revenue = inputs.base_revenue
    enterprise_value = 0.0
    final_fcf = 0.0
    for year in range(1, inputs.years + 1):
        revenue *= 1.0 + inputs.revenue_growth
        ebit = revenue * inputs.ebit_margin
        nopat = ebit * (1.0 - inputs.tax_rate)
        reinvestment = nopat * inputs.reinvestment_rate
        fcf = nopat - reinvestment
        discount_factor = (1.0 + inputs.wacc) ** year
        pv_fcf = fcf / discount_factor
        enterprise_value += pv_fcf
        final_fcf = fcf
        rows.append(
            {
                "year": float(year),
                "revenue": revenue,
                "ebit": ebit,
                "nopat": nopat,
                "reinvestment": reinvestment,
                "free_cash_flow": fcf,
                "pv_free_cash_flow": pv_fcf,
            }
        )

    terminal_value = final_fcf * (1.0 + inputs.terminal_growth) / (inputs.wacc - inputs.terminal_growth)
    terminal_pv = terminal_value / ((1.0 + inputs.wacc) ** inputs.years)
    enterprise_value += terminal_pv
    equity_value = enterprise_value + inputs.cash - inputs.debt
    value_per_share = equity_value / inputs.shares

    return {
        "projection": rows,
        "terminal_value": terminal_value,
        "terminal_pv": terminal_pv,
        "enterprise_value": enterprise_value,
        "equity_value": equity_value,
        "value_per_share": value_per_share,
    }


def multiples(
    enterprise_value: float,
    equity_value: float,
    revenue: float,
    ebitda: float,
    net_income: float,
    book_value: float,
) -> dict[str, float | None]:
    return {
        "ev_sales": enterprise_value / revenue if revenue else None,
        "ev_ebitda": enterprise_value / ebitda if ebitda else None,
        "pe": equity_value / net_income if net_income else None,
        "pb": equity_value / book_value if book_value else None,
    }


def sensitivity_grid(
    base: DCFInputs,
    wacc_values: list[float],
    terminal_growth_values: list[float],
) -> list[dict[str, float | str]]:
    rows: list[dict[str, float | str]] = []
    for wacc in wacc_values:
        for terminal_growth in terminal_growth_values:
            scenario = DCFInputs(
                base_revenue=base.base_revenue,
                revenue_growth=base.revenue_growth,
                ebit_margin=base.ebit_margin,
                tax_rate=base.tax_rate,
                reinvestment_rate=base.reinvestment_rate,
                wacc=wacc,
                terminal_growth=terminal_growth,
                cash=base.cash,
                debt=base.debt,
                shares=base.shares,
                years=base.years,
            )
            if wacc <= terminal_growth:
                rows.append({"wacc": wacc, "terminal_growth": terminal_growth, "value_per_share": "invalid"})
                continue
            result = run_dcf(scenario)
            rows.append(
                {
                    "wacc": wacc,
                    "terminal_growth": terminal_growth,
                    "value_per_share": round(float(result["value_per_share"]), 4),
                    "enterprise_value": round(float(result["enterprise_value"]), 2),
                }
            )
    return rows
