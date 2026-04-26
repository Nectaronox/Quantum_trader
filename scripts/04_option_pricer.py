from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from quant_trader.data_io import write_csv_rows
from quant_trader.options import BlackScholesInput, finite_difference_greeks, greeks, option_surface
from quant_trader.paths import PROCESSED_DIR, ensure_data_dirs


def main() -> None:
    parser = argparse.ArgumentParser(description="Black-Scholes price, Greeks, and simple surface.")
    parser.add_argument("--option-type", choices=["call", "put"], default="call")
    parser.add_argument("--spot", type=float, default=100.0)
    parser.add_argument("--strike", type=float, default=100.0)
    parser.add_argument("--rate", type=float, default=0.04)
    parser.add_argument("--vol", type=float, default=0.25)
    parser.add_argument("--time", type=float, default=0.5)
    parser.add_argument("--output", type=Path, default=PROCESSED_DIR / "option_surface.csv")
    args = parser.parse_args()

    ensure_data_dirs()
    inputs = BlackScholesInput(
        option_type=args.option_type,
        spot=args.spot,
        strike=args.strike,
        rate=args.rate,
        vol=args.vol,
        time_to_expiry=args.time,
    )
    analytic = greeks(inputs)
    fd = finite_difference_greeks(inputs)
    rows = option_surface(
        inputs,
        spot_multipliers=[0.8, 0.9, 1.0, 1.1, 1.2],
        vols=[0.10, 0.20, 0.30, 0.40, 0.50],
    )
    write_csv_rows(args.output, rows)
    print(f"wrote {args.output}")
    print("analytic", {key: round(value, 6) for key, value in analytic.items()})
    print("finite_difference", {key: round(value, 6) for key, value in fd.items()})


if __name__ == "__main__":
    main()
