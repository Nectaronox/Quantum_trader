from __future__ import annotations

import json
import unittest

import context  # noqa: F401
from quant_trader.agent import build_sft_example, validate_chat_jsonl
from quant_trader.altdata import load_sample_altdata, score_text
from quant_trader.paths import PROCESSED_DIR
from quant_trader.quant_formulas import (
    expected_shortfall,
    information_coefficient,
    inverse_volatility_weights,
    kelly_fraction,
    market_impact_square_root,
    time_series_momentum,
    value_at_risk,
)


class AltDataAgentQuantTest(unittest.TestCase):
    def test_sample_altdata_scores_categories(self) -> None:
        records = load_sample_altdata()
        self.assertGreaterEqual(len(records), 3)
        scored = [score_text(record) for record in records]
        self.assertTrue(any(row["cat_geopolitical"] > 0 for row in scored))
        self.assertTrue(any(row["cat_retail_mood"] > 0 for row in scored))

    def test_quant_formulas_are_bounded(self) -> None:
        self.assertEqual(time_series_momentum([100, 101, 103, 106], lookback=2), 1)
        self.assertEqual(kelly_fraction(0.1, 0.01, cap=0.25), 0.25)
        weights = inverse_volatility_weights({"A": 0.1, "B": 0.2})
        self.assertAlmostEqual(sum(weights.values()), 1.0)
        returns = [-0.05, -0.02, 0.01, 0.03, 0.04]
        self.assertLessEqual(value_at_risk(returns), 0.0)
        self.assertLessEqual(expected_shortfall(returns), value_at_risk(returns))
        self.assertGreater(market_impact_square_root(1000, 100000, 0.2), 0.0)
        self.assertGreater(information_coefficient([1, 2, 3], [1, 2, 3]), 0.9)

    def test_chat_jsonl_validation(self) -> None:
        example = build_sft_example(
            "What happened?",
            [{"timestamp": "2026-01-01", "source_url": "https://example.com"}],
            {"claim": "sample", "confidence": 0.5},
        )
        path = PROCESSED_DIR / "_test_train.jsonl"
        path.write_text(json.dumps(example, ensure_ascii=False) + "\n", encoding="utf-8")
        self.assertEqual(validate_chat_jsonl(path), [])


if __name__ == "__main__":
    unittest.main()
