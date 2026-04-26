from __future__ import annotations

import unittest

import context  # noqa: F401
from quant_trader.filings import extract_opendart_fundamentals
from quant_trader.paper import Order, alpaca_order_payload


class FilingsPaperFormatsTest(unittest.TestCase):
    def test_opendart_payload_maps_core_fields(self) -> None:
        payload = {
            "status": "000",
            "list": [
                {"corp_name": "테스트전자", "bsns_year": "2025", "reprt_code": "11011", "sj_div": "IS", "account_nm": "매출액", "thstrm_amount": "1,000"},
                {"corp_name": "테스트전자", "bsns_year": "2025", "reprt_code": "11011", "sj_div": "IS", "account_nm": "영업이익", "thstrm_amount": "120"},
                {"corp_name": "테스트전자", "bsns_year": "2025", "reprt_code": "11011", "sj_div": "IS", "account_nm": "당기순이익", "thstrm_amount": "90"},
                {"corp_name": "테스트전자", "bsns_year": "2025", "reprt_code": "11011", "sj_div": "CF", "account_nm": "영업활동 현금흐름", "thstrm_amount": "150"},
                {"corp_name": "테스트전자", "bsns_year": "2025", "reprt_code": "11011", "sj_div": "CF", "account_nm": "유형자산의 취득", "thstrm_amount": "(40)"},
                {"corp_name": "테스트전자", "bsns_year": "2025", "reprt_code": "11011", "sj_div": "BS", "account_nm": "부채총계", "thstrm_amount": "500"},
                {"corp_name": "테스트전자", "bsns_year": "2025", "reprt_code": "11011", "sj_div": "BS", "account_nm": "현금및현금성자산", "thstrm_amount": "200"},
            ],
        }
        row = extract_opendart_fundamentals(payload, ticker="000000")
        self.assertEqual(row.revenue, 1000)
        self.assertEqual(row.capex, 40)
        self.assertEqual(row.cash, 200)

    def test_alpaca_payload_shape(self) -> None:
        payload = alpaca_order_payload(Order("SPY", "BUY", 3, 500))
        self.assertEqual(payload["symbol"], "SPY")
        self.assertEqual(payload["side"], "buy")
        self.assertEqual(payload["type"], "market")
        self.assertEqual(payload["time_in_force"], "day")


if __name__ == "__main__":
    unittest.main()
