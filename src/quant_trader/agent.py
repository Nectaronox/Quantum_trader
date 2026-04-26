from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .data_io import read_csv_rows, write_jsonl
from .paths import PROCESSED_DIR


SYSTEM_PROMPT = """You are a quant research copilot. You do not predict prices directly.
You extract evidence, identify market channels, state uncertainty, and produce risk-aware scenarios.
Every claim needs timestamped evidence and source URLs when available."""


def build_research_prompt(evidence_rows: list[dict[str, Any]], question: str) -> list[dict[str, str]]:
    evidence = json.dumps(evidence_rows[:30], ensure_ascii=False, indent=2)
    user = (
        f"Question: {question}\n\n"
        "Use the evidence below. Return JSON with claim, evidence, timestamp, source_url, "
        "confidence, market_channels, risk_flags, and next_experiment.\n\n"
        f"Evidence:\n{evidence}"
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]


def build_sft_example(question: str, evidence_rows: list[dict[str, Any]], answer: dict[str, Any]) -> dict[str, Any]:
    messages = build_research_prompt(evidence_rows, question)
    messages.append({"role": "assistant", "content": json.dumps(answer, ensure_ascii=False)})
    return {"messages": messages}


def make_sample_finetune_dataset(output: Path = PROCESSED_DIR / "finetune_sft_sample.jsonl") -> Path:
    text_signal_path = PROCESSED_DIR / "text_signals.csv"
    macro_path = PROCESSED_DIR / "macro_state.csv"
    evidence: list[dict[str, Any]] = []
    if text_signal_path.exists():
        evidence.extend(read_csv_rows(text_signal_path)[-10:])
    if macro_path.exists():
        evidence.extend(read_csv_rows(macro_path)[-3:])

    answer = {
        "claim": "Inflation and geopolitical risk should be treated as scenario inputs, not standalone buy/sell signals.",
        "evidence": evidence[:5],
        "timestamp": "point_in_time_from_input",
        "source_url": [row.get("url", "") for row in evidence if row.get("url")],
        "confidence": 0.55,
        "market_channels": ["rates", "energy", "equity_risk_premium", "credit_spread"],
        "risk_flags": ["small_sample", "news_sentiment_is_noisy", "requires_oos_validation"],
        "next_experiment": "Run event study on 2Y yield, oil, SPY, HYG around event timestamps.",
    }
    example = build_sft_example(
        "How should current macro and geopolitical evidence affect a multi-asset risk view?",
        evidence,
        answer,
    )
    write_jsonl(output, [example])
    return output


def validate_chat_jsonl(path: Path) -> list[str]:
    errors: list[str] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            try:
                item = json.loads(line)
            except json.JSONDecodeError as exc:
                errors.append(f"line {line_no}: invalid JSON: {exc}")
                continue
            messages = item.get("messages")
            if not isinstance(messages, list) or len(messages) < 2:
                errors.append(f"line {line_no}: messages must be a non-empty conversation")
                continue
            roles = [message.get("role") for message in messages if isinstance(message, dict)]
            if "system" not in roles or "user" not in roles or "assistant" not in roles:
                errors.append(f"line {line_no}: expected system, user, and assistant messages")
    return errors
