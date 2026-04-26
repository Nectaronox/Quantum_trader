from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from quant_trader.fusion import build_research_packet
from quant_trader.paths import PROCESSED_DIR, ensure_data_dirs


def main() -> None:
    parser = argparse.ArgumentParser(description="Fuse macro, market, fundamentals, and alt-data into one research packet.")
    parser.add_argument("--output", type=Path, default=PROCESSED_DIR / "integrated_research_packet.json")
    args = parser.parse_args()

    ensure_data_dirs()
    output = build_research_packet(args.output)
    print(f"wrote {output}")
    print(f"wrote {PROCESSED_DIR / 'integrated_channel_scores.csv'}")


if __name__ == "__main__":
    main()
