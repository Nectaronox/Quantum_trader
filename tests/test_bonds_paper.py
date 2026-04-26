from __future__ import annotations

import unittest

import context  # noqa: F401
from quant_trader.bonds import BondInput, duration_convexity, price
from quant_trader.paper import Account, Position, RiskLimits, generate_rebalance_orders, risk_check_orders


class BondsPaperTest(unittest.TestCase):
    def test_bond_price_and_duration_are_positive(self) -> None:
        bond = BondInput(face=100, coupon_rate=0.04, yield_to_maturity=0.05, years_to_maturity=5)
        self.assertGreater(price(bond), 0)
        self.assertGreater(duration_convexity(bond)["modified_duration"], 0)

    def test_paper_orders_have_risk_status(self) -> None:
        account = Account(cash=100000, positions=[Position("SPY", 10, 500)])
        orders = generate_rebalance_orders(account, {"SPY": 0.5, "BIL": 0.5}, {"SPY": 500, "BIL": 91})
        checked = risk_check_orders(account, orders, RiskLimits(max_order_notional=100000))
        self.assertGreater(len(checked), 0)
        self.assertIn("approved", checked[0])


if __name__ == "__main__":
    unittest.main()
