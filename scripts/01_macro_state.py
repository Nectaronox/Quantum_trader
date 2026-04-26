from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from quant_trader.env import load_env_file
from quant_trader.macro import build_macro_state, interpret_latest, save_macro_state
from quant_trader.paths import PROCESSED_DIR, ensure_data_dirs


def main() -> None:
    parser = argparse.ArgumentParser(description="Build macro_state.csv with trailing z-scores.")
    parser.add_argument("--source", choices=["sample", "fred"], default="sample")
    parser.add_argument("--frequency", choices=["M", "W"], default="M")
    parser.add_argument("--start", default=None)
    parser.add_argument("--end", default=None)
    parser.add_argument("--window", type=int, default=36)
    parser.add_argument("--output", type=Path, default=PROCESSED_DIR / "macro_state.csv")
    args = parser.parse_args()

    load_env_file()
    ensure_data_dirs()
    panel = build_macro_state(
        source=args.source,
        frequency=args.frequency,
        start=args.start,
        end=args.end,
        window=args.window,
    )
    save_macro_state(panel, args.output)
    print(f"wrote {args.output}")
    print(interpret_latest(panel))


if __name__ == "__main__":
    main()
