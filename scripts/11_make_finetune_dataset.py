from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from quant_trader.agent import make_sample_finetune_dataset, validate_chat_jsonl
from quant_trader.paths import PROCESSED_DIR, ensure_data_dirs


def main() -> None:
    parser = argparse.ArgumentParser(description="Build and validate a sample SFT JSONL dataset for the quant research agent.")
    parser.add_argument("--output", type=Path, default=PROCESSED_DIR / "finetune_sft_sample.jsonl")
    args = parser.parse_args()

    ensure_data_dirs()
    output = make_sample_finetune_dataset(args.output)
    errors = validate_chat_jsonl(output)
    print(f"wrote {output}")
    if errors:
        for error in errors:
            print(error)
        raise SystemExit(1)
    print("validated chat JSONL")


if __name__ == "__main__":
    main()
