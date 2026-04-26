from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from quant_trader.data_io import read_csv_rows, write_csv_rows, write_jsonl
from quant_trader.env import load_env_file
from quant_trader.paper import (
    Account,
    RiskLimits,
    alpaca_order_payloads,
    generate_rebalance_orders,
    risk_check_orders,
    submit_alpaca_order,
)
from quant_trader.paths import PROCESSED_DIR, SAMPLE_DIR, ensure_data_dirs


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate paper-trading rebalance orders with pre-trade risk checks.")
    parser.add_argument("--targets", type=Path, default=SAMPLE_DIR / "paper_targets.csv")
    parser.add_argument("--cash", type=float, default=100000.0)
    parser.add_argument("--output", type=Path, default=PROCESSED_DIR / "paper_orders.csv")
    parser.add_argument("--alpaca-output", type=Path, default=PROCESSED_DIR / "alpaca_orders.jsonl")
    parser.add_argument("--submit-alpaca", action="store_true", help="Submit approved orders to Alpaca paper trading.")
    args = parser.parse_args()

    load_env_file()
    ensure_data_dirs()
    rows = read_csv_rows(args.targets)
    prices = {row["symbol"]: float(row["price"]) for row in rows}
    targets = {row["symbol"]: float(row["target_weight"]) for row in rows}
    account = Account(cash=args.cash, positions=[])
    orders = generate_rebalance_orders(account, targets, prices)
    checked = risk_check_orders(
        account,
        orders,
        RiskLimits(max_gross_exposure=1.0, max_symbol_weight=0.5, max_order_notional=50000.0),
    )
    write_csv_rows(args.output, checked)
    alpaca_payloads = alpaca_order_payloads(checked)
    write_jsonl(args.alpaca_output, alpaca_payloads)
    print(f"wrote {args.output}")
    print(f"wrote {args.alpaca_output}")
    for row in checked:
        status = "APPROVED" if row["approved"] else "BLOCKED"
        print(f"{status} {row['side']} {row['quantity']} {row['symbol']} notional={row['notional']:.2f} reason={row['risk_reason']}")
    if args.submit_alpaca:
        for payload in alpaca_payloads:
            response = submit_alpaca_order(payload)
            print(f"submitted {payload['side']} {payload['qty']} {payload['symbol']} id={response.get('id')}")


if __name__ == "__main__":
    main()
