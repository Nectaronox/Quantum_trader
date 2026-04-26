from __future__ import annotations

import unittest

import context  # noqa: F401
from quant_trader.valuation import DCFInputs, run_dcf, sensitivity_grid


class ValuationTest(unittest.TestCase):
    def test_dcf_returns_positive_value(self) -> None:
        inputs = DCFInputs(
            base_revenue=1000,
            revenue_growth=0.05,
            ebit_margin=0.2,
            tax_rate=0.25,
            reinvestment_rate=0.4,
            wacc=0.09,
            terminal_growth=0.02,
            cash=50,
            debt=100,
            shares=10,
        )
        result = run_dcf(inputs)
        self.assertGreater(result["enterprise_value"], 0)
        self.assertGreater(result["value_per_share"], 0)

    def test_invalid_terminal_growth_is_marked(self) -> None:
        inputs = DCFInputs(1000, 0.05, 0.2, 0.25, 0.4, 0.09, 0.02, 50, 100, 10)
        rows = sensitivity_grid(inputs, wacc_values=[0.02], terminal_growth_values=[0.03])
        self.assertEqual(rows[0]["value_per_share"], "invalid")


if __name__ == "__main__":
    unittest.main()
