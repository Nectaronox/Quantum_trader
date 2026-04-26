from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from quant_trader.altdata import (
    fetch_gdelt_doc,
    fetch_rss,
    fetch_x_recent,
    load_altdata_config,
    load_sample_altdata,
    save_default_altdata,
)
from quant_trader.env import load_env_file
from quant_trader.paths import ensure_data_dirs


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest news/SNS/geopolitical alternative data into point-in-time records.")
    parser.add_argument("--source", choices=["sample", "rss", "gdelt", "x"], default="sample")
    parser.add_argument("--query", default=None)
    parser.add_argument("--max-records", type=int, default=25)
    args = parser.parse_args()

    load_env_file()
    ensure_data_dirs()
    config = load_altdata_config()
    records = []
    if args.source == "sample":
        records = load_sample_altdata()
    elif args.source == "rss":
        for feed in config.get("rss_feeds", []):
            records.extend(fetch_rss(feed["url"], source=feed["name"]))
    elif args.source == "gdelt":
        if args.query:
            records = fetch_gdelt_doc(args.query, max_records=args.max_records)
        else:
            for query in config.get("gdelt_queries", []):
                query_limit = min(int(query.get("max_records", args.max_records)), args.max_records)
                records.extend(fetch_gdelt_doc(query["query"], max_records=query_limit))
    elif args.source == "x":
        if args.query:
            records = fetch_x_recent(args.query, max_results=args.max_records)
        else:
            for query in config.get("x_queries", []):
                records.extend(fetch_x_recent(query["query"], max_results=int(query.get("max_results", args.max_records))))

    save_default_altdata(records)
    print(f"wrote {len(records)} records to data\\processed\\altdata_events.jsonl")
    print("wrote text signals to data\\processed\\text_signals.csv")


if __name__ == "__main__":
    main()
