from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from quant_trader.data_io import read_csv_rows, write_csv_rows
from quant_trader.paths import PROCESSED_DIR, ensure_data_dirs
from quant_trader.quant_formulas import expected_shortfall, inverse_volatility_weights, kelly_fraction, time_series_momentum, value_at_risk, volatility_target_weight
from quant_trader.stats import mean, stdev


def main() -> None:
    parser = argparse.ArgumentParser(description="Run canonical quant formulas on market_features.csv.")
    parser.add_argument("--input", type=Path, default=PROCESSED_DIR / "market_features.csv")
    parser.add_argument("--output", type=Path, default=PROCESSED_DIR / "quant_formula_signals.csv")
    args = parser.parse_args()

    ensure_data_dirs()
    rows = read_csv_rows(args.input)
    by_symbol: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        by_symbol.setdefault(row["symbol"], []).append(row)

    vols: dict[str, float] = {}
    output_rows = []
    for symbol, items in by_symbol.items():
        items = sorted(items, key=lambda item: item["date"])
        closes = [float(item["close"]) for item in items if item.get("close")]
        returns = [float(item["return_1d"]) for item in items if item.get("return_1d")]
        if len(returns) < 20:
            continue
        realized_vol = stdev(returns[-63:]) * (252 ** 0.5) if len(returns) >= 10 else 0.0
        vols[symbol] = realized_vol
        variance = stdev(returns[-63:]) ** 2 if len(returns) >= 10 else 0.0
        output_rows.append(
            {
                "symbol": symbol,
                "date": items[-1]["date"],
                "ts_momentum_63d": time_series_momentum(closes, lookback=63),
                "vol_63d_ann": round(realized_vol, 8),
                "vol_target_weight_10pct": round(volatility_target_weight(realized_vol, target_vol=0.10), 6),
                "kelly_fraction_capped": round(kelly_fraction(mean(returns[-63:]), variance, cap=0.25), 6),
                "var_5pct_1d": round(value_at_risk(returns[-252:], alpha=0.05), 8),
                "es_5pct_1d": round(expected_shortfall(returns[-252:], alpha=0.05), 8),
            }
        )

    rp = inverse_volatility_weights(vols)
    for row in output_rows:
        row["inverse_vol_weight"] = round(rp.get(row["symbol"], 0.0), 6)

    write_csv_rows(args.output, output_rows)
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
