from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from quant_trader.backtest import holdout_experiment, purged_embargo_split, walk_forward_experiment
from quant_trader.data_io import write_csv_rows, write_json
from quant_trader.paths import PROCESSED_DIR, ensure_data_dirs


def main() -> None:
    parser = argparse.ArgumentParser(description="Show how random feature selection overfits in sample.")
    parser.add_argument("--periods", type=int, default=1000)
    parser.add_argument("--features", type=int, default=100)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--cost-bps", type=float, default=1.0)
    args = parser.parse_args()

    ensure_data_dirs()
    holdout_results, trial_log = holdout_experiment(
        periods=args.periods,
        features=args.features,
        seed=args.seed,
        cost_bps=args.cost_bps,
    )
    walk_result, walk_log = walk_forward_experiment(
        periods=args.periods,
        features=args.features,
        seed=args.seed,
        cost_bps=args.cost_bps,
    )
    summary = [item.to_dict() for item in holdout_results] + [walk_result.to_dict()]
    summary_path = PROCESSED_DIR / "backtest_hygiene_summary.csv"
    trials_path = PROCESSED_DIR / "multiple_testing_log.csv"
    split_path = PROCESSED_DIR / "purged_embargo_example.json"
    write_csv_rows(summary_path, summary)
    write_csv_rows(trials_path, trial_log + walk_log)
    write_json(split_path, purged_embargo_split(n=args.periods, test_start=600, test_end=700, purge=5, embargo=10))

    print(f"wrote {summary_path}")
    print(f"wrote {trials_path}")
    print(f"wrote {split_path}")
    for row in summary:
        print(f"{row['name']}: sharpe={row['sharpe']:.3f}, mdd={row['max_drawdown']:.3f}, turnover={row['turnover']:.3f}")


if __name__ == "__main__":
    main()
