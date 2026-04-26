from __future__ import annotations

import csv
import datetime as dt
import json
import math
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from .data_io import read_csv_rows, write_csv_rows
from .paths import CONFIG_DIR, PROCESSED_DIR
from .stats import mean, stdev


def load_market_universe(path: Path = CONFIG_DIR / "market_universe.csv") -> list[dict[str, str]]:
    return read_csv_rows(path)


def fetch_stooq_daily(stooq_symbol: str, start: str | None = None, end: str | None = None) -> list[dict[str, Any]]:
    params: dict[str, str] = {"s": stooq_symbol.lower(), "i": "d"}
    if start:
        params["d1"] = start.replace("-", "")
    if end:
        params["d2"] = end.replace("-", "")
    url = "https://stooq.com/q/d/l/?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={"User-Agent": "QuantTraderStarter/0.1"})
    with urllib.request.urlopen(request, timeout=45) as response:
        text = response.read().decode("utf-8")
    rows = list(csv.DictReader(text.splitlines()))
    out: list[dict[str, Any]] = []
    for row in rows:
        if not row or row.get("Close") in (None, "", "No data"):
            continue
        out.append(
            {
                "date": row["Date"],
                "open": float(row["Open"]),
                "high": float(row["High"]),
                "low": float(row["Low"]),
                "close": float(row["Close"]),
                "volume": float(row.get("Volume") or 0),
            }
        )
    return out


def _unix_time(date_text: str) -> int:
    date = dt.datetime.fromisoformat(date_text).replace(tzinfo=dt.UTC)
    return int(date.timestamp())


def fetch_yahoo_daily(symbol: str, start: str | None = None, end: str | None = None) -> list[dict[str, Any]]:
    if start:
        period1 = _unix_time(start)
    else:
        period1 = _unix_time((dt.date.today() - dt.timedelta(days=365)).isoformat())
    if end:
        period2 = _unix_time(end) + 86400
    else:
        period2 = int(dt.datetime.now(dt.UTC).timestamp())
    params = urllib.parse.urlencode(
        {
            "period1": period1,
            "period2": period2,
            "interval": "1d",
            "events": "history",
            "includeAdjustedClose": "true",
        }
    )
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?{params}"
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 QuantTraderStarter/0.1"})
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
    result = (payload.get("chart", {}).get("result") or [None])[0]
    if not result:
        return []
    timestamps = result.get("timestamp") or []
    quote = (result.get("indicators", {}).get("quote") or [{}])[0]
    adjclose = (result.get("indicators", {}).get("adjclose") or [{}])[0].get("adjclose") or []
    rows: list[dict[str, Any]] = []
    for idx, timestamp in enumerate(timestamps):
        close = _list_get(adjclose, idx) or _list_get(quote.get("close") or [], idx)
        if close is None:
            continue
        date = dt.datetime.fromtimestamp(timestamp, tz=dt.UTC).date().isoformat()
        rows.append(
            {
                "date": date,
                "open": float(_list_get(quote.get("open") or [], idx) or close),
                "high": float(_list_get(quote.get("high") or [], idx) or close),
                "low": float(_list_get(quote.get("low") or [], idx) or close),
                "close": float(close),
                "volume": float(_list_get(quote.get("volume") or [], idx) or 0),
            }
        )
    return rows


def _list_get(values: list[Any], index: int) -> Any:
    if index < 0 or index >= len(values):
        return None
    return values[index]


def price_panel_from_stooq(
    universe: list[dict[str, str]],
    start: str | None = None,
    end: str | None = None,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in universe:
        symbol = item["symbol"]
        stooq_symbol = item["stooq_symbol"]
        try:
            records = fetch_stooq_daily(stooq_symbol, start=start, end=end)
        except Exception as exc:
            print(f"warning: failed to fetch {symbol} from Stooq: {exc}", file=sys.stderr)
            continue
        for record in records:
            rows.append(
                {
                    "symbol": symbol,
                    "asset_class": item.get("asset_class", ""),
                    "region": item.get("region", ""),
                    "role": item.get("role", ""),
                    **record,
                }
            )
    return rows


def price_panel_from_yahoo(
    universe: list[dict[str, str]],
    start: str | None = None,
    end: str | None = None,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in universe:
        symbol = item["symbol"]
        try:
            records = fetch_yahoo_daily(symbol, start=start, end=end)
        except Exception as exc:
            print(f"warning: failed to fetch {symbol} from Yahoo: {exc}", file=sys.stderr)
            continue
        for record in records:
            rows.append(
                {
                    "symbol": symbol,
                    "asset_class": item.get("asset_class", ""),
                    "region": item.get("region", ""),
                    "role": item.get("role", ""),
                    **record,
                }
            )
    return rows


def sample_price_panel(universe: list[dict[str, str]], start: str = "2025-01-01", periods: int = 160) -> list[dict[str, Any]]:
    start_date = dt.date.fromisoformat(start)
    rows: list[dict[str, Any]] = []
    for idx, item in enumerate(universe):
        base = 50.0 + idx * 12.0
        drift = 0.0001 * ((idx % 3) - 1)
        vol = 0.008 + idx * 0.001
        price = base
        day_count = 0
        current = start_date
        while day_count < periods:
            if current.weekday() >= 5:
                current += dt.timedelta(days=1)
                continue
            shock = math.sin(day_count / 7.0 + idx) * vol + drift
            price = max(1.0, price * (1.0 + shock))
            rows.append(
                {
                    "symbol": item["symbol"],
                    "asset_class": item.get("asset_class", ""),
                    "region": item.get("region", ""),
                    "role": item.get("role", ""),
                    "date": current.isoformat(),
                    "open": round(price * 0.997, 4),
                    "high": round(price * 1.006, 4),
                    "low": round(price * 0.994, 4),
                    "close": round(price, 4),
                    "volume": 1000000 + idx * 50000 + day_count * 100,
                }
            )
            day_count += 1
            current += dt.timedelta(days=1)
    return rows


def add_market_features(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_symbol: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        by_symbol.setdefault(str(row["symbol"]), []).append(row)
    out: list[dict[str, Any]] = []
    for symbol, items in by_symbol.items():
        items = sorted(items, key=lambda item: item["date"])
        closes: list[float] = []
        returns: list[float] = []
        for item in items:
            close = float(item["close"])
            ret = math.nan
            if closes and closes[-1] > 0:
                ret = close / closes[-1] - 1.0
            closes.append(close)
            if math.isfinite(ret):
                returns.append(ret)
            trailing_21 = returns[-21:]
            trailing_63 = returns[-63:]
            mom_63 = close / closes[-64] - 1.0 if len(closes) >= 64 and closes[-64] > 0 else math.nan
            row = dict(item)
            row["return_1d"] = round(ret, 8) if math.isfinite(ret) else ""
            row["vol_21d_ann"] = round(stdev(trailing_21) * math.sqrt(252), 8) if len(trailing_21) >= 5 else ""
            row["mom_63d"] = round(mom_63, 8) if math.isfinite(mom_63) else ""
            row["mean_return_63d"] = round(mean(trailing_63), 8) if trailing_63 else ""
            out.append(row)
    return out


def save_market_outputs(rows: list[dict[str, Any]]) -> tuple[Path, Path]:
    prices_path = PROCESSED_DIR / "market_prices.csv"
    features_path = PROCESSED_DIR / "market_features.csv"
    write_csv_rows(prices_path, rows)
    write_csv_rows(features_path, add_market_features(rows))
    return prices_path, features_path
