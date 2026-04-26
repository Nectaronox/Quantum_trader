from __future__ import annotations

import unittest

import context  # noqa: F401
from quant_trader.options import BlackScholesInput, finite_difference_greeks, greeks, price


class OptionsTest(unittest.TestCase):
    def test_atm_call_price_and_delta_are_reasonable(self) -> None:
        inputs = BlackScholesInput("call", spot=100, strike=100, rate=0.05, vol=0.2, time_to_expiry=1)
        self.assertAlmostEqual(price(inputs), 10.4506, places=3)
        self.assertAlmostEqual(greeks(inputs)["delta"], 0.6368, places=3)

    def test_finite_difference_delta_matches_analytic(self) -> None:
        inputs = BlackScholesInput("put", spot=100, strike=105, rate=0.03, vol=0.25, time_to_expiry=0.75)
        analytic = greeks(inputs)
        fd = finite_difference_greeks(inputs)
        self.assertAlmostEqual(analytic["delta"], fd["delta"], places=3)


if __name__ == "__main__":
    unittest.main()
