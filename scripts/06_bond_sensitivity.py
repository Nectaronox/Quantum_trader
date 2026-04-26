from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from quant_trader.bonds import BondInput, duration_convexity, rate_shock_table
from quant_trader.data_io import write_csv_rows
from quant_trader.paths import PROCESSED_DIR, ensure_data_dirs


def main() -> None:
    parser = argparse.ArgumentParser(description="Bond duration, convexity, and rate shock sensitivity.")
    parser.add_argument("--face", type=float, default=100.0)
    parser.add_argument("--coupon", type=float, default=0.04)
    parser.add_argument("--ytm", type=float, default=0.045)
    parser.add_argument("--years", type=float, default=10.0)
    parser.add_argument("--payments", type=int, default=2)
    parser.add_argument("--output", type=Path, default=PROCESSED_DIR / "bond_rate_shocks.csv")
    args = parser.parse_args()

    ensure_data_dirs()
    bond = BondInput(args.face, args.coupon, args.ytm, args.years, args.payments)
    metrics = duration_convexity(bond)
    rows = rate_shock_table(bond, shocks_bps=[-200, -100, -50, 0, 50, 100, 200])
    write_csv_rows(args.output, rows)
    print(f"wrote {args.output}")
    print({key: round(value, 6) for key, value in metrics.items()})


if __name__ == "__main__":
    main()
