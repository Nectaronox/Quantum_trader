from __future__ import annotations

import unittest

import context  # noqa: F401
from quant_trader.backtest import holdout_experiment, purged_embargo_split


class BacktestTest(unittest.TestCase):
    def test_holdout_experiment_outputs_is_and_oos(self) -> None:
        results, trials = holdout_experiment(periods=300, features=20, seed=1)
        self.assertEqual(len(results), 2)
        self.assertGreater(len(trials), 20)
        self.assertTrue(results[0].name.endswith("_IS"))
        self.assertTrue(results[1].name.endswith("_OOS"))

    def test_purged_embargo_split_excludes_near_test(self) -> None:
        split = purged_embargo_split(n=100, test_start=40, test_end=50, purge=3, embargo=4)
        self.assertNotIn(39, split["train"])
        self.assertNotIn(50, split["train"])
        self.assertIn(36, split["train"])
        self.assertIn(54, split["train"])


if __name__ == "__main__":
    unittest.main()
