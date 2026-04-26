from __future__ import annotations

import csv
import datetime as dt
import math
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .data_io import read_csv_rows, read_json, write_csv_rows
from .paths import CONFIG_DIR, PROCESSED_DIR, SAMPLE_DIR
from .stats import zscore


@dataclass(frozen=True)
class MacroSeriesSpec:
    name: str
    fred_id: str
    description: str = ""


def load_macro_specs(path: Path = CONFIG_DIR / "macro_series.json") -> list[MacroSeriesSpec]:
    payload = read_json(path)
    return [MacroSeriesSpec(**item) for item in payload]


def _parse_float(value: Any) -> float | None:
    if value in (None, "", "."):
        return None
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(out):
        return None
    return out


def _period_key(date_text: str, frequency: str) -> str:
    date = dt.date.fromisoformat(date_text)
    if frequency.upper() == "W":
        iso = date.isocalendar()
        return f"{iso.year}-W{iso.week:02d}"
    return f"{date.year:04d}-{date.month:02d}"


def fetch_fred_graph_csv(series_id: str, start: str | None = None, end: str | None = None) -> list[tuple[str, float]]:
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
    with urllib.request.urlopen(url, timeout=30) as response:
        text = response.read().decode("utf-8")
    rows = list(csv.DictReader(text.splitlines()))
    out: list[tuple[str, float]] = []
    for row in rows:
        date_text = row.get("observation_date") or row.get("DATE") or row.get("date")
        value = _parse_float(row.get(series_id))
        if date_text is None or value is None:
            continue
        if start and date_text < start:
            continue
        if end and date_text > end:
            continue
        out.append((date_text, value))
    return out


def load_sample_panel(path: Path = SAMPLE_DIR / "macro_sample.csv") -> list[dict[str, float | str]]:
    rows = read_csv_rows(path)
    cleaned: list[dict[str, float | str]] = []
    for row in rows:
        item: dict[str, float | str] = {"date": row["date"]}
        for key, value in row.items():
            if key == "date":
                continue
            parsed = _parse_float(value)
            if parsed is not None:
                item[key] = parsed
        cleaned.append(item)
    return cleaned


def resample_last(records: list[tuple[str, float]], frequency: str = "M") -> list[tuple[str, float]]:
    buckets: dict[str, tuple[str, float]] = {}
    for date_text, value in sorted(records):
        buckets[_period_key(date_text, frequency)] = (date_text, value)
    # Label each bucket by the actual last observation date. This avoids giving
    # incomplete current-month data a future month-end timestamp.
    return [(date_text, value) for _, (date_text, value) in sorted(buckets.items())]


def build_panel_from_fred(
    specs: list[MacroSeriesSpec],
    frequency: str = "M",
    start: str | None = None,
    end: str | None = None,
) -> list[dict[str, float | str]]:
    series_maps: dict[str, dict[str, float]] = {}
    all_dates: set[str] = set()
    for spec in specs:
        records = resample_last(fetch_fred_graph_csv(spec.fred_id, start=start, end=end), frequency=frequency)
        mapping = {date_text: value for date_text, value in records}
        series_maps[spec.name] = mapping
        all_dates.update(mapping)

    panel: list[dict[str, float | str]] = []
    last_values: dict[str, float] = {}
    for date_text in sorted(all_dates):
        row: dict[str, float | str] = {"date": date_text}
        for spec in specs:
            if date_text in series_maps[spec.name]:
                last_values[spec.name] = series_maps[spec.name][date_text]
            if spec.name in last_values:
                row[spec.name] = last_values[spec.name]
        panel.append(row)
    return panel


def add_curve_slope(panel: list[dict[str, float | str]]) -> None:
    for row in panel:
        ten = row.get("ten_year_yield")
        two = row.get("two_year_yield")
        if isinstance(ten, float) and isinstance(two, float):
            row["curve_slope_10y_2y"] = ten - two


def add_trailing_zscores(panel: list[dict[str, float | str]], window: int = 36) -> list[dict[str, float | str]]:
    if not panel:
        return []
    keys: list[str] = []
    for row in panel:
        for key in row:
            if key != "date" and key not in keys:
                keys.append(key)
    histories: dict[str, list[float]] = {key: [] for key in keys}
    out: list[dict[str, float | str]] = []
    for row in sorted(panel, key=lambda item: str(item["date"])):
        enriched = dict(row)
        for key in keys:
            value = row.get(key)
            if isinstance(value, (float, int)):
                history = histories[key][-window:]
                score = zscore(float(value), history) if len(history) >= 6 else math.nan
                enriched[f"z_{key}"] = round(score, 6) if math.isfinite(score) else ""
                histories[key].append(float(value))
        out.append(enriched)
    return out


def interpret_latest(panel: list[dict[str, float | str]]) -> str:
    if not panel:
        return "데이터가 없어 시장 상태를 해석할 수 없습니다."
    latest = panel[-1]
    z_policy = float(latest.get("z_policy_rate") or 0.0)
    z_cpi = float(latest.get("z_cpi") or 0.0)
    z_unemployment = float(latest.get("z_unemployment") or 0.0)
    z_two_year = float(latest.get("z_two_year_yield") or 0.0)
    z_breakeven = float(latest.get("z_ten_year_breakeven") or 0.0)
    z_credit = float(latest.get("z_high_yield_spread") or 0.0)
    candidates = {
        "성장 둔화": z_unemployment,
        "인플레 압력": max(z_cpi, z_breakeven),
        "인플레 둔화": -min(z_cpi, z_breakeven),
        "긴축 완화 기대": -(z_policy + z_two_year) / 2.0,
        "크레딧 스트레스": z_credit,
    }
    regime, score = max(candidates.items(), key=lambda item: item[1])
    date_text = latest.get("date", "latest")
    if score < 0.5:
        return f"{date_text} 기준 샘플/입력 데이터에서는 한 가지 매크로 신호가 뚜렷하게 우세하지 않습니다(max_score={score:.2f})."
    return f"{date_text} 기준 샘플/입력 데이터에서는 '{regime}' 신호가 가장 큽니다(score={score:.2f})."


def build_macro_state(
    source: str = "sample",
    frequency: str = "M",
    start: str | None = None,
    end: str | None = None,
    window: int = 36,
) -> list[dict[str, float | str]]:
    if source == "sample":
        panel = load_sample_panel()
    elif source == "fred":
        panel = build_panel_from_fred(load_macro_specs(), frequency=frequency, start=start, end=end)
    else:
        raise ValueError("source must be 'sample' or 'fred'")
    add_curve_slope(panel)
    return add_trailing_zscores(panel, window=window)


def save_macro_state(panel: list[dict[str, float | str]], path: Path = PROCESSED_DIR / "macro_state.csv") -> None:
    write_csv_rows(path, panel)
