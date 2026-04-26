from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from quant_trader.env import load_env_file
from quant_trader.market import load_market_universe, price_panel_from_stooq, price_panel_from_yahoo, sample_price_panel, save_market_outputs
from quant_trader.paths import ensure_data_dirs


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch multi-asset market data and compute basic features.")
    parser.add_argument("--source", choices=["sample", "stooq", "yahoo"], default="sample")
    parser.add_argument("--start", default="2024-01-01")
    parser.add_argument("--end", default=None)
    args = parser.parse_args()

    load_env_file()
    ensure_data_dirs()
    universe = load_market_universe()
    if args.source == "sample":
        rows = sample_price_panel(universe, start=args.start)
    elif args.source == "stooq":
        rows = price_panel_from_stooq(universe, start=args.start, end=args.end)
        if not rows:
            raise RuntimeError("No Stooq rows were fetched. Check network access or use --source sample.")
    else:
        rows = price_panel_from_yahoo(universe, start=args.start, end=args.end)
        if not rows:
            raise RuntimeError("No Yahoo rows were fetched. Check network access or use --source sample.")
    prices_path, features_path = save_market_outputs(rows)
    print(f"wrote {prices_path}")
    print(f"wrote {features_path}")
    print(f"rows={len(rows)} symbols={len({row['symbol'] for row in rows})}")


if __name__ == "__main__":
    main()
