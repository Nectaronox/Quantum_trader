from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from .data_io import read_csv_rows, write_csv_rows, write_json
from .paths import PROCESSED_DIR


def _float(value: Any, default: float = 0.0) -> float:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return default
    return out if math.isfinite(out) else default


def latest_row(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    rows = read_csv_rows(path)
    return rows[-1] if rows else {}


def summarize_text_signals(path: Path = PROCESSED_DIR / "text_signals.csv") -> dict[str, Any]:
    if not path.exists():
        return {}
    rows = read_csv_rows(path)
    if not rows:
        return {}
    category_totals: dict[str, float] = {}
    for row in rows:
        for key, value in row.items():
            if key.startswith("cat_"):
                category_totals[key[4:]] = category_totals.get(key[4:], 0.0) + _float(value)
    avg_sentiment = sum(_float(row.get("sentiment")) for row in rows) / len(rows)
    avg_intensity = sum(_float(row.get("intensity")) for row in rows) / len(rows)
    return {
        "records": len(rows),
        "avg_sentiment": round(avg_sentiment, 6),
        "avg_intensity": round(avg_intensity, 6),
        "categories": {key: round(value, 4) for key, value in sorted(category_totals.items())},
    }


def summarize_market(path: Path = PROCESSED_DIR / "quant_formula_signals.csv") -> dict[str, Any]:
    if not path.exists():
        return {}
    rows = read_csv_rows(path)
    if not rows:
        return {}
    positive_momentum = sum(1 for row in rows if _float(row.get("ts_momentum_63d")) > 0)
    negative_momentum = sum(1 for row in rows if _float(row.get("ts_momentum_63d")) < 0)
    avg_vol = sum(_float(row.get("vol_63d_ann")) for row in rows) / len(rows)
    worst_es = min(_float(row.get("es_5pct_1d"), 0.0) for row in rows)
    return {
        "symbols": len(rows),
        "positive_momentum": positive_momentum,
        "negative_momentum": negative_momentum,
        "avg_vol_63d_ann": round(avg_vol, 6),
        "worst_es_5pct_1d": round(worst_es, 6),
    }


def summarize_fundamentals(path: Path = PROCESSED_DIR / "company_cash_vs_earnings.csv") -> dict[str, Any]:
    if not path.exists():
        return {}
    rows = read_csv_rows(path)
    if not rows:
        return {}
    latest = rows[-1]
    return {
        "company": latest.get("company", ""),
        "ticker": latest.get("ticker", ""),
        "period": latest.get("period", ""),
        "free_cash_flow": _float(latest.get("free_cash_flow")),
        "cfo_to_net_income": _float(latest.get("cfo_to_net_income")),
    }


def build_channel_scores() -> list[dict[str, Any]]:
    macro = latest_row(PROCESSED_DIR / "macro_state.csv")
    text = summarize_text_signals()
    market = summarize_market()
    fundamentals = summarize_fundamentals()
    cats = text.get("categories", {}) if text else {}

    inflation_pressure = max(_float(macro.get("z_cpi")), _float(macro.get("z_ten_year_breakeven")))
    policy_easing = -(_float(macro.get("z_policy_rate")) + _float(macro.get("z_two_year_yield"))) / 2.0
    geopolitics = _float(cats.get("geopolitical")) + 0.5 * _float(cats.get("politics"))
    energy = _float(cats.get("energy"))
    retail = _float(cats.get("retail_mood")) * _float(text.get("avg_sentiment")) if text else 0.0
    market_trend = _float(market.get("positive_momentum")) - _float(market.get("negative_momentum"))
    cash_quality = _float(fundamentals.get("cfo_to_net_income")) - 1.0 if fundamentals else 0.0

    rows = [
        {
            "channel": "rates_inflation",
            "score": round(inflation_pressure - policy_easing, 6),
            "direction": "risk_off_when_positive",
            "evidence": "CPI/breakeven z-scores minus easing impulse",
        },
        {
            "channel": "geopolitical",
            "score": round(geopolitics, 6),
            "direction": "risk_off_when_positive",
            "evidence": "GDELT/RSS/X geopolitical and politics category counts",
        },
        {
            "channel": "energy_supply",
            "score": round(energy + inflation_pressure * 0.25, 6),
            "direction": "energy_inflation_when_positive",
            "evidence": "Energy event count plus inflation pressure",
        },
        {
            "channel": "market_trend",
            "score": round(market_trend, 6),
            "direction": "risk_on_when_positive",
            "evidence": "Count of positive minus negative time-series momentum signals",
        },
        {
            "channel": "retail_mood",
            "score": round(retail, 6),
            "direction": "crowding_when_large_abs",
            "evidence": "Retail mood category times average social/news sentiment",
        },
        {
            "channel": "fundamental_quality",
            "score": round(cash_quality, 6),
            "direction": "quality_when_positive",
            "evidence": "CFO to net income minus one",
        },
    ]
    return rows


def build_research_packet(output: Path = PROCESSED_DIR / "integrated_research_packet.json") -> Path:
    packet = {
        "macro_latest": latest_row(PROCESSED_DIR / "macro_state.csv"),
        "text_summary": summarize_text_signals(),
        "market_summary": summarize_market(),
        "fundamentals_summary": summarize_fundamentals(),
        "channel_scores": build_channel_scores(),
        "agent_instruction": "Use this packet as evidence. Do not produce a trade without risk checks and source-grounded reasoning.",
    }
    write_json(output, packet)
    write_csv_rows(PROCESSED_DIR / "integrated_channel_scores.csv", packet["channel_scores"])
    return output
