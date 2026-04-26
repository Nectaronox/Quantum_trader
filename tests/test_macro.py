from __future__ import annotations

import unittest

import context  # noqa: F401
from quant_trader.macro import build_macro_state, interpret_latest


class MacroTest(unittest.TestCase):
    def test_sample_macro_state_has_zscores_and_slope(self) -> None:
        panel = build_macro_state(source="sample", window=6)
        self.assertGreater(len(panel), 10)
        self.assertIn("curve_slope_10y_2y", panel[-1])
        self.assertIn("z_policy_rate", panel[-1])
        self.assertIsInstance(interpret_latest(panel), str)


if __name__ == "__main__":
    unittest.main()
