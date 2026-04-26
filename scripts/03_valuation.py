from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from quant_trader.data_io import read_json, write_csv_rows
from quant_trader.paths import PROCESSED_DIR, SAMPLE_DIR, ensure_data_dirs
from quant_trader.valuation import DCFInputs, multiples, run_dcf, sensitivity_grid


def _inputs(payload: dict, scenario: dict) -> DCFInputs:
    return DCFInputs(
        base_revenue=float(payload["base_revenue"]),
        revenue_growth=float(scenario["revenue_growth"]),
        ebit_margin=float(scenario["ebit_margin"]),
        tax_rate=float(scenario["tax_rate"]),
        reinvestment_rate=float(scenario["reinvestment_rate"]),
        wacc=float(scenario["wacc"]),
        terminal_growth=float(scenario["terminal_growth"]),
        cash=float(payload["cash"]),
        debt=float(payload["debt"]),
        shares=float(payload["shares"]),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run simple DCF and multiple valuation scenarios.")
    parser.add_argument("--input", type=Path, default=SAMPLE_DIR / "valuation_inputs.json")
    parser.add_argument("--output", type=Path, default=PROCESSED_DIR / "valuation_sensitivity.csv")
    args = parser.parse_args()

    ensure_data_dirs()
    payload = read_json(args.input)
    scenario_rows = []
    base_inputs = None
    for name, scenario in payload["scenarios"].items():
        inputs = _inputs(payload, scenario)
        base_inputs = inputs if name == "base" else base_inputs
        result = run_dcf(inputs)
        mults = multiples(
            enterprise_value=float(result["enterprise_value"]),
            equity_value=float(result["equity_value"]),
            revenue=float(payload["base_revenue"]),
            ebitda=float(payload["ebitda"]),
            net_income=float(payload["net_income"]),
            book_value=float(payload["book_value"]),
        )
        scenario_rows.append(
            {
                "scenario": name,
                "enterprise_value": round(float(result["enterprise_value"]), 2),
                "equity_value": round(float(result["equity_value"]), 2),
                "value_per_share": round(float(result["value_per_share"]), 4),
                **{key: round(value, 4) if value is not None else "" for key, value in mults.items()},
            }
        )

    scenario_path = args.output.with_name("valuation_scenarios.csv")
    write_csv_rows(scenario_path, scenario_rows)
    if base_inputs is None:
        base_inputs = _inputs(payload, payload["scenarios"]["base"])
    grid = sensitivity_grid(
        base_inputs,
        wacc_values=[0.075, 0.085, 0.095, 0.105, 0.115],
        terminal_growth_values=[0.01, 0.02, 0.03, 0.04],
    )
    write_csv_rows(args.output, grid)
    print(f"wrote {scenario_path}")
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
