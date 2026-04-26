from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import os
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .data_io import read_json, write_csv_rows, write_jsonl
from .paths import CONFIG_DIR, PROCESSED_DIR, SAMPLE_DIR


POSITIVE_TERMS = {
    "beat",
    "growth",
    "breakout",
    "upgrade",
    "surge",
    "rally",
    "dovish",
    "easing",
    "buy",
    "bullish",
    "strong",
    "improved",
}

NEGATIVE_TERMS = {
    "miss",
    "war",
    "invasion",
    "sanctions",
    "default",
    "downgrade",
    "recession",
    "hawkish",
    "fraud",
    "weak",
    "stress",
    "disruption",
    "contested",
}

CATEGORY_TERMS = {
    "geopolitical": {"war", "missile", "invasion", "sanctions", "ceasefire", "coup", "blockade"},
    "politics": {"election", "policy", "regulation", "tariff", "congress", "government"},
    "central_bank": {"fed", "central bank", "rate cut", "rate hike", "inflation", "dovish", "hawkish"},
    "energy": {"oil", "gas", "lng", "opec", "pipeline", "refinery", "crude"},
    "credit": {"default", "spread", "bankruptcy", "downgrade", "liquidity"},
    "retail_mood": {"moon", "calls", "puts", "buy the dip", "short squeeze", "breakout", "panic"},
    "fundamentals": {"revenue", "margin", "cash flow", "capex", "inventory", "guidance"},
}


@dataclass(frozen=True)
class AltDataRecord:
    source: str
    source_type: str
    collected_at: str
    published_at: str
    title: str
    text: str
    url: str
    author: str = ""
    raw_id: str = ""
    symbols: tuple[str, ...] = ()
    raw: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "source": self.source,
            "source_type": self.source_type,
            "collected_at": self.collected_at,
            "published_at": self.published_at,
            "title": self.title,
            "text": self.text,
            "url": self.url,
            "author": self.author,
            "raw_id": self.raw_id or stable_id(self.url or self.title + self.text),
            "symbols": list(self.symbols),
        }
        payload["raw_hash"] = stable_id(json.dumps(self.raw or {}, sort_keys=True, ensure_ascii=False))
        payload["raw"] = self.raw or {}
        return payload


def now_utc() -> str:
    return dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def stable_id(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8", errors="ignore")).hexdigest()[:24]


def load_altdata_config(path: Path = CONFIG_DIR / "data_sources.json") -> dict[str, Any]:
    return read_json(path)


def load_sample_altdata(path: Path = SAMPLE_DIR / "altdata_events_sample.jsonl") -> list[AltDataRecord]:
    rows: list[AltDataRecord] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            item = json.loads(line)
            item["symbols"] = tuple(item.get("symbols") or ())
            rows.append(AltDataRecord(**item))
    return rows


def fetch_rss(url: str, source: str = "rss") -> list[AltDataRecord]:
    with urllib.request.urlopen(url, timeout=30) as response:
        xml_text = response.read()
    root = ET.fromstring(xml_text)
    collected_at = now_utc()
    records: list[AltDataRecord] = []
    for item in root.findall(".//item"):
        title = item.findtext("title") or ""
        link = item.findtext("link") or ""
        description = strip_html(item.findtext("description") or "")
        published = item.findtext("pubDate") or collected_at
        records.append(
            AltDataRecord(
                source=source,
                source_type="rss",
                collected_at=collected_at,
                published_at=published,
                title=title.strip(),
                text=description.strip(),
                url=link.strip(),
                raw_id=stable_id(link or title),
                raw={"feed": url},
            )
        )
    return records


def fetch_gdelt_doc(query: str, max_records: int = 25, timespan: str = "1d") -> list[AltDataRecord]:
    params = urllib.parse.urlencode(
        {
            "query": query,
            "mode": "artlist",
            "format": "json",
            "maxrecords": max_records,
            "timespan": timespan,
            "sort": "hybridrel",
        }
    )
    url = f"https://api.gdeltproject.org/api/v2/doc/doc?{params}"
    with urllib.request.urlopen(url, timeout=45) as response:
        payload = json.loads(response.read().decode("utf-8"))
    collected_at = now_utc()
    records: list[AltDataRecord] = []
    for article in payload.get("articles", []):
        title = article.get("title") or ""
        article_url = article.get("url") or ""
        records.append(
            AltDataRecord(
                source="gdelt_doc",
                source_type="news",
                collected_at=collected_at,
                published_at=article.get("seendate") or collected_at,
                title=title,
                text=article.get("domain") or "",
                url=article_url,
                author=article.get("sourcecountry") or "",
                raw_id=stable_id(article_url or title),
                raw=article,
            )
        )
    return records


def fetch_x_recent(query: str, max_results: int = 25, bearer_token: str | None = None) -> list[AltDataRecord]:
    bearer_token = bearer_token or os.getenv("X_BEARER_TOKEN")
    if not bearer_token:
        raise RuntimeError("X_BEARER_TOKEN is required for X API recent search.")
    endpoint = os.getenv("X_RECENT_SEARCH_URL", "https://api.x.com/2/tweets/search/recent")
    params = urllib.parse.urlencode(
        {
            "query": query,
            "max_results": max(10, min(max_results, 100)),
            "tweet.fields": "created_at,author_id,public_metrics,lang",
        }
    )
    request = urllib.request.Request(
        f"{endpoint}?{params}",
        headers={"Authorization": f"Bearer {bearer_token}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
    collected_at = now_utc()
    records: list[AltDataRecord] = []
    for tweet in payload.get("data", []):
        tweet_id = str(tweet.get("id", ""))
        records.append(
            AltDataRecord(
                source="x_recent_search",
                source_type="social",
                collected_at=collected_at,
                published_at=tweet.get("created_at") or collected_at,
                title="",
                text=tweet.get("text") or "",
                url=f"https://x.com/i/web/status/{tweet_id}" if tweet_id else "",
                author=str(tweet.get("author_id") or ""),
                raw_id=tweet_id,
                raw=tweet,
            )
        )
    return records


def strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", " ", text).replace("&amp;", "&").strip()


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z][a-zA-Z\-']+", text.lower())


def score_text(record: AltDataRecord | dict[str, Any]) -> dict[str, Any]:
    if isinstance(record, AltDataRecord):
        payload = record.to_dict()
    else:
        payload = record
    text = f"{payload.get('title', '')} {payload.get('text', '')}".lower()
    tokens = tokenize(text)
    token_set = set(tokens)
    pos = sum(1 for term in POSITIVE_TERMS if term in text or term in token_set)
    neg = sum(1 for term in NEGATIVE_TERMS if term in text or term in token_set)
    denominator = max(pos + neg, 1)
    sentiment = (pos - neg) / denominator

    categories: dict[str, int] = {}
    for category, terms in CATEGORY_TERMS.items():
        categories[category] = sum(1 for term in terms if term in text)

    intensity = min(1.0, math.log1p(sum(categories.values()) + pos + neg) / 3.0)
    return {
        "raw_id": payload.get("raw_id") or stable_id(text),
        "source": payload.get("source", ""),
        "source_type": payload.get("source_type", ""),
        "collected_at": payload.get("collected_at", ""),
        "published_at": payload.get("published_at", ""),
        "url": payload.get("url", ""),
        "symbols": ";".join(payload.get("symbols", []) or []),
        "sentiment": round(sentiment, 6),
        "intensity": round(intensity, 6),
        "positive_hits": pos,
        "negative_hits": neg,
        **{f"cat_{key}": value for key, value in categories.items()},
    }


def aggregate_signal_rows(records: list[AltDataRecord]) -> list[dict[str, Any]]:
    return [score_text(record) for record in records]


def save_altdata(records: list[AltDataRecord], raw_path: Path, signal_path: Path) -> None:
    write_jsonl(raw_path, [record.to_dict() for record in records])
    write_csv_rows(signal_path, aggregate_signal_rows(records))


def save_default_altdata(records: list[AltDataRecord]) -> None:
    save_altdata(
        records,
        PROCESSED_DIR / "altdata_events.jsonl",
        PROCESSED_DIR / "text_signals.csv",
    )
