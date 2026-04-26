from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from quant_trader.filings import (
    OPENDART_REPORTS,
    extract_opendart_fundamentals,
    extract_us_fundamentals,
    fetch_opendart_single_account,
    fetch_sec_companyfacts,
    find_opendart_corp_code,
    load_sample_fundamentals,
    write_fundamentals,
)
from quant_trader.env import load_env_file
from quant_trader.paths import PROCESSED_DIR, ensure_data_dirs


def main() -> None:
    parser = argparse.ArgumentParser(description="Parse company fundamentals from sample data or SEC companyfacts.")
    parser.add_argument("--sample", action="store_true", help="Use bundled US + Korea sample fundamentals.")
    parser.add_argument("--fetch-sec", action="store_true", help="Fetch one US company through SEC companyfacts API.")
    parser.add_argument("--fetch-opendart", action="store_true", help="Fetch one Korean company through OpenDART.")
    parser.add_argument("--cik", default="0000789019", help="SEC CIK. Default is Microsoft.")
    parser.add_argument("--ticker", default="MSFT")
    parser.add_argument("--corp-code", default=None, help="OpenDART corp_code. If omitted, use stock code/name lookup.")
    parser.add_argument("--stock-code", default="005930", help="Korean stock code for OpenDART lookup.")
    parser.add_argument("--corp-name", default=None, help="Korean company name for OpenDART lookup.")
    parser.add_argument("--bsns-year", default="2025", help="Business year for OpenDART.")
    parser.add_argument("--reprt-code", default="annual", help="OpenDART report code or alias: annual, q1, half, q3.")
    parser.add_argument("--output", type=Path, default=PROCESSED_DIR / "company_fundamentals.csv")
    args = parser.parse_args()

    load_env_file()
    ensure_data_dirs()
    if args.fetch_sec:
        facts = fetch_sec_companyfacts(args.cik)
        rows = [extract_us_fundamentals(facts, ticker=args.ticker)]
    elif args.fetch_opendart:
        reprt_code = OPENDART_REPORTS.get(args.reprt_code, args.reprt_code)
        corp_code = args.corp_code
        ticker = args.stock_code
        if not corp_code:
            company = find_opendart_corp_code(stock_code=args.stock_code, corp_name=args.corp_name)
            corp_code = company["corp_code"]
            ticker = company["stock_code"] or args.stock_code
        payload = fetch_opendart_single_account(
            corp_code=corp_code,
            bsns_year=args.bsns_year,
            reprt_code=reprt_code,
        )
        rows = [extract_opendart_fundamentals(payload, ticker=ticker, period=f"{args.bsns_year}-{reprt_code}")]
    else:
        rows = load_sample_fundamentals()

    written = write_fundamentals(rows, args.output)
    for path in written:
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
