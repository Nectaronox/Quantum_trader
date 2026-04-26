from __future__ import annotations

import os
import xml.etree.ElementTree as ET
import zipfile
import urllib.request
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Any

from .data_io import read_json, write_csv_rows, write_jsonl
from .paths import PROCESSED_DIR, SAMPLE_DIR


FIELD_CONCEPTS: dict[str, list[str]] = {
    "revenue": [
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "Revenues",
        "SalesRevenueNet",
    ],
    "operating_income": ["OperatingIncomeLoss"],
    "net_income": ["NetIncomeLoss", "ProfitLoss"],
    "cash_from_operations": [
        "NetCashProvidedByUsedInOperatingActivities",
        "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations",
    ],
    "capex": [
        "PaymentsToAcquirePropertyPlantAndEquipment",
        "PaymentsToAcquireProductiveAssets",
    ],
    "total_debt": [
        "LongTermDebtAndFinanceLeaseObligationsCurrent",
        "LongTermDebtAndFinanceLeaseObligationsNoncurrent",
        "LongTermDebtAndFinanceLeaseObligations",
        "LongTermDebtCurrent",
        "LongTermDebtNoncurrent",
        "LongTermDebt",
        "ShortTermBorrowings",
        "ShortTermBorrowingsCurrent",
        "CommercialPaper",
    ],
    "cash": ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"],
    "stock_based_compensation": ["ShareBasedCompensation"],
}

SHARE_CONCEPTS = ["EntityCommonStockSharesOutstanding", "WeightedAverageNumberOfDilutedSharesOutstanding"]
DEBT_GROUPS = (
    (
        "LongTermDebtAndFinanceLeaseObligationsCurrent",
        "LongTermDebtAndFinanceLeaseObligationsNoncurrent",
        "ShortTermBorrowings",
        "CommercialPaper",
    ),
    ("LongTermDebtCurrent", "LongTermDebtNoncurrent", "ShortTermBorrowings", "CommercialPaper"),
    ("LongTermDebtAndFinanceLeaseObligations", "ShortTermBorrowings", "CommercialPaper"),
    ("LongTermDebt", "ShortTermBorrowings", "CommercialPaper"),
)

OPENDART_AMOUNT_FIELDS = ("thstrm_amount", "frmtrm_amount", "bfefrmtrm_amount")
OPENDART_REPORTS = {
    "annual": "11011",
    "q1": "11013",
    "half": "11012",
    "q3": "11014",
}


@dataclass(frozen=True)
class FundamentalRow:
    company: str
    ticker: str
    country: str
    period: str
    currency: str
    revenue: float | None
    operating_income: float | None
    net_income: float | None
    cash_from_operations: float | None
    capex: float | None
    total_debt: float | None
    cash: float | None
    shares: float | None
    dilutive_items: str | None
    stock_based_compensation: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()


def load_sample_fundamentals(path: Path = SAMPLE_DIR / "fundamentals_sample.json") -> list[FundamentalRow]:
    payload = read_json(path)
    return [FundamentalRow(**item) for item in payload]


def fetch_sec_companyfacts(cik: str, user_agent: str | None = None) -> dict[str, Any]:
    cik_digits = cik.strip().lstrip("0")
    padded = cik_digits.zfill(10)
    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{padded}.json"
    user_agent = user_agent or os.getenv("SEC_USER_AGENT")
    if not user_agent:
        raise RuntimeError("SEC_USER_AGENT is required for SEC API calls.")
    request = urllib.request.Request(url, headers={"User-Agent": user_agent, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(request, timeout=30) as response:
        import gzip
        import json

        raw = response.read()
        if response.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        return json.loads(raw.decode("utf-8"))


def fetch_opendart_corp_codes(api_key: str | None = None) -> list[dict[str, str]]:
    api_key = api_key or os.getenv("OPENDART_API_KEY")
    if not api_key:
        raise RuntimeError("OPENDART_API_KEY is required for OpenDART API calls.")
    url = f"https://opendart.fss.or.kr/api/corpCode.xml?crtfc_key={api_key}"
    with urllib.request.urlopen(url, timeout=60) as response:
        raw = response.read()
    with zipfile.ZipFile(BytesIO(raw)) as archive:
        xml_name = archive.namelist()[0]
        root = ET.fromstring(archive.read(xml_name))
    rows: list[dict[str, str]] = []
    for item in root.findall("list"):
        rows.append(
            {
                "corp_code": (item.findtext("corp_code") or "").strip(),
                "corp_name": (item.findtext("corp_name") or "").strip(),
                "stock_code": (item.findtext("stock_code") or "").strip(),
                "modify_date": (item.findtext("modify_date") or "").strip(),
            }
        )
    return rows


def find_opendart_corp_code(
    stock_code: str | None = None,
    corp_name: str | None = None,
    api_key: str | None = None,
) -> dict[str, str]:
    rows = fetch_opendart_corp_codes(api_key=api_key)
    if stock_code:
        normalized = stock_code.strip()
        for row in rows:
            if row["stock_code"] == normalized:
                return row
    if corp_name:
        normalized_name = corp_name.strip().lower()
        for row in rows:
            if row["corp_name"].lower() == normalized_name:
                return row
        for row in rows:
            if normalized_name in row["corp_name"].lower():
                return row
    raise ValueError("No OpenDART company matched the provided stock_code/corp_name.")


def fetch_opendart_single_account(
    corp_code: str,
    bsns_year: str,
    reprt_code: str = "11011",
    api_key: str | None = None,
    fs_div: str = "CFS",
) -> dict[str, Any]:
    api_key = api_key or os.getenv("OPENDART_API_KEY")
    if not api_key:
        raise RuntimeError("OPENDART_API_KEY is required for OpenDART API calls.")
    query = (
        f"crtfc_key={api_key}&corp_code={corp_code}&bsns_year={bsns_year}"
        f"&reprt_code={reprt_code}&fs_div={fs_div}"
    )
    url = f"https://opendart.fss.or.kr/api/fnlttSinglAcnt.json?{query}"
    with urllib.request.urlopen(url, timeout=60) as response:
        import json

        return json.loads(response.read().decode("utf-8"))


def _opendart_amount(row: dict[str, Any]) -> float | None:
    for field in OPENDART_AMOUNT_FIELDS:
        value = row.get(field)
        if value not in (None, "", "-"):
            text = str(value).replace(",", "").replace(" ", "")
            negative = text.startswith("(") and text.endswith(")")
            text = text.strip("()")
            try:
                amount = float(text)
            except ValueError:
                continue
            return -amount if negative else amount
    return None


def _match_opendart_amount(rows: list[dict[str, Any]], names: tuple[str, ...], statements: tuple[str, ...] = ()) -> float | None:
    for row in rows:
        account = str(row.get("account_nm", ""))
        statement = str(row.get("sj_div", ""))
        if statements and statement not in statements:
            continue
        if any(name in account for name in names):
            return _opendart_amount(row)
    return None


def extract_opendart_fundamentals(
    payload: dict[str, Any],
    ticker: str = "",
    country: str = "KR",
    period: str | None = None,
) -> FundamentalRow:
    status = payload.get("status")
    if status not in ("000", None):
        message = payload.get("message", "OpenDART request failed")
        raise RuntimeError(f"OpenDART status={status}: {message}")
    rows = payload.get("list") or []
    if not rows:
        raise RuntimeError("OpenDART returned no financial statement rows.")
    first = rows[0]
    period = period or f"{first.get('bsns_year', 'latest')}-{first.get('reprt_code', '')}"
    revenue = _match_opendart_amount(rows, ("매출액", "영업수익", "수익(매출액)"), ("IS", "CIS"))
    operating_income = _match_opendart_amount(rows, ("영업이익",), ("IS", "CIS"))
    net_income = _match_opendart_amount(rows, ("당기순이익", "분기순이익", "반기순이익"), ("IS", "CIS"))
    cfo = _match_opendart_amount(rows, ("영업활동",), ("CF",))
    capex = _match_opendart_amount(rows, ("유형자산의 취득", "유형자산 취득", "Property"), ("CF",))
    total_debt = _match_opendart_amount(rows, ("부채총계",), ("BS",))
    cash = _match_opendart_amount(rows, ("현금및현금성자산", "현금 및 현금성자산"), ("BS",))
    return FundamentalRow(
        company=str(first.get("corp_name", "Unknown OpenDART filer")),
        ticker=ticker,
        country=country,
        period=period,
        currency="KRW",
        revenue=revenue,
        operating_income=operating_income,
        net_income=net_income,
        cash_from_operations=cfo,
        capex=abs(capex) if capex is not None else None,
        total_debt=total_debt,
        cash=cash,
        shares=None,
        dilutive_items="Check DART notes for treasury shares, preferred shares, convertibles, and employee equity plans.",
        stock_based_compensation=None,
    )


def _latest_unit_fact(concept_payload: dict[str, Any], unit_candidates: tuple[str, ...], forms: tuple[str, ...]) -> dict[str, Any] | None:
    units = concept_payload.get("units", {})
    candidates: list[dict[str, Any]] = []
    for unit in unit_candidates:
        for fact in units.get(unit, []):
            if fact.get("form") in forms and fact.get("val") is not None:
                candidates.append(fact)
    if not candidates:
        return None
    return max(candidates, key=lambda item: (str(item.get("fy", "")), str(item.get("filed", "")), str(item.get("end", ""))))


def _extract_field(facts: dict[str, Any], concepts: list[str], units: tuple[str, ...] = ("USD",), forms: tuple[str, ...] = ("10-K", "10-Q")) -> tuple[float | None, dict[str, Any] | None]:
    us_gaap = facts.get("facts", {}).get("us-gaap", {})
    for concept in concepts:
        payload = us_gaap.get(concept)
        if not payload:
            continue
        fact = _latest_unit_fact(payload, units, forms)
        if fact is not None:
            return float(fact["val"]), fact
    return None, None


def _extract_shares(facts: dict[str, Any]) -> float | None:
    dei = facts.get("facts", {}).get("dei", {})
    us_gaap = facts.get("facts", {}).get("us-gaap", {})
    for namespace in (dei, us_gaap):
        for concept in SHARE_CONCEPTS:
            payload = namespace.get(concept)
            if not payload:
                continue
            fact = _latest_unit_fact(payload, ("shares", "Shares"), ("10-K", "10-Q", "8-K"))
            if fact is not None:
                return float(fact["val"])
    return None


def _extract_total_debt(facts: dict[str, Any]) -> float | None:
    for group in DEBT_GROUPS:
        parts: list[float] = []
        has_core_debt = False
        for concept in group:
            value, _ = _extract_field(facts, [concept])
            if value is not None:
                parts.append(value)
                if concept not in ("ShortTermBorrowings", "ShortTermBorrowingsCurrent", "CommercialPaper"):
                    has_core_debt = True
        if parts and has_core_debt:
            return sum(parts)
    return None


def extract_us_fundamentals(companyfacts: dict[str, Any], ticker: str = "") -> FundamentalRow:
    entity_name = companyfacts.get("entityName") or "Unknown SEC filer"
    values: dict[str, float | None] = {}
    latest_fact: dict[str, Any] | None = None
    for field, concepts in FIELD_CONCEPTS.items():
        value, fact = _extract_field(companyfacts, concepts)
        values[field] = value
        latest_fact = latest_fact or fact

    period = "latest"
    if latest_fact:
        fy = latest_fact.get("fy")
        fp = latest_fact.get("fp")
        period = f"FY{fy}" if fp == "FY" else f"{fy}-{fp}"

    capex = values.get("capex")
    if capex is not None:
        capex = abs(capex)

    return FundamentalRow(
        company=entity_name,
        ticker=ticker,
        country="US",
        period=period,
        currency="USD",
        revenue=values.get("revenue"),
        operating_income=values.get("operating_income"),
        net_income=values.get("net_income"),
        cash_from_operations=values.get("cash_from_operations"),
        capex=capex,
        total_debt=_extract_total_debt(companyfacts),
        cash=values.get("cash"),
        shares=_extract_shares(companyfacts),
        dilutive_items="Check SBC, options, RSUs, convertibles, and diluted share reconciliation in footnotes.",
        stock_based_compensation=values.get("stock_based_compensation"),
    )


def cash_vs_earnings_rows(rows: list[FundamentalRow]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for row in rows:
        cfo = row.cash_from_operations
        capex = row.capex
        fcf = cfo - capex if cfo is not None and capex is not None else None
        quality = cfo / row.net_income if cfo is not None and row.net_income not in (None, 0) else None
        out.append(
            {
                "company": row.company,
                "ticker": row.ticker,
                "period": row.period,
                "net_income": row.net_income,
                "cash_from_operations": cfo,
                "capex": capex,
                "free_cash_flow": fcf,
                "cfo_to_net_income": quality,
            }
        )
    return out


def write_fundamentals(
    rows: list[FundamentalRow],
    output: Path = PROCESSED_DIR / "company_fundamentals.csv",
) -> list[Path]:
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = [row.to_dict() for row in rows]
    written: list[Path] = []
    suffix = output.suffix.lower()

    if suffix == ".jsonl":
        write_jsonl(output, payload)
        written.append(output)
    elif suffix == ".parquet":
        try:
            import pandas as pd  # type: ignore

            pd.DataFrame(payload).to_parquet(output, index=False)
            written.append(output)
        except Exception:
            fallback = output.with_suffix(".csv")
            write_csv_rows(fallback, payload)
            written.append(fallback)
    else:
        write_csv_rows(output, payload)
        written.append(output)

    comparison = output.with_name("company_cash_vs_earnings.csv")
    write_csv_rows(comparison, cash_vs_earnings_rows(rows))
    written.append(comparison)
    return written
