# Run locally: python finetune/create_report_dataset.py
# Then upload data/report_dataset.json to Colab manually or via Drive
"""Generate synthetic report training data with pure Python templates."""

from __future__ import annotations

import json
import random
import re
from pathlib import Path

import pandas as pd

INPUT_PATH = Path("./data/fundamental_dataset.csv")
OUTPUT_PATH = Path("./data/report_dataset.json")
EXAMPLES_PER_ROW = 4
random.seed(42)


def _company_from_text(text: str) -> str:
    """Extract the company name from a fundamental summary string."""
    match = re.search(r"Company:\s*(.*?)\.", text)
    return match.group(1) if match else "Synthetic Corp"


def _signal_from_votes(signals: list[str]) -> str:
    """Return the majority signal across agent outputs."""
    counts = {"BUY": 0, "HOLD": 0, "SELL": 0}
    for signal in signals:
        counts[signal] += 1
    return max(counts, key=counts.get)


def _agent_output(row: pd.Series, idx: int) -> dict:
    """Build realistic synthetic agent output for report fine-tuning."""
    signal = row["label"]
    ticker = f"SYNTH{idx + 1:03d}"
    company = _company_from_text(row["text"])
    market = random.choice(["US", "NSE", "BSE"])
    currency = "USD" if market == "US" else "INR"
    technical_signal = random.choice(["BUY", "HOLD", "SELL"])
    sentiment_signal = random.choice(["BUY", "HOLD", "SELL"])
    final_signal = _signal_from_votes([signal, technical_signal, sentiment_signal])
    bullish_pct = round(random.uniform(35, 75), 1)
    bearish_pct = round(random.uniform(10, 45), 1)
    neutral_pct = round(max(0, 100 - bullish_pct - bearish_pct), 1)

    return {
        "ticker": ticker,
        "market": market,
        "currency": currency,
        "company_name": company,
        "price": round(random.uniform(25, 750), 2),
        "fundamental": {
            "summary": row["text"],
            "signal": signal,
            "confidence": round(random.uniform(62, 94), 1),
            "pe_ratio": round(random.uniform(8, 38), 2),
            "roe": round(random.uniform(4, 32), 2),
            "debt_equity": round(random.uniform(0.1, 2.4), 2),
            "revenue_growth": round(random.uniform(-8, 28), 2),
        },
        "technical": {
            "signal": technical_signal,
            "rsi": round(random.uniform(28, 74), 2),
            "macd_signal": random.choice(["bullish", "bearish"]),
            "trend": random.choice(["uptrend", "downtrend", "sideways"]),
            "sma_50": round(random.uniform(20, 700), 2),
            "sma_200": round(random.uniform(20, 650), 2),
        },
        "sentiment": {
            "signal": sentiment_signal,
            "bullish_pct": bullish_pct,
            "bearish_pct": bearish_pct,
            "neutral_pct": neutral_pct,
            "top_headlines": [
                f"{company} shares move as investors review earnings outlook",
                f"Analysts update growth expectations for {company}",
            ],
        },
        "risk": {
            "beta": round(random.uniform(0.6, 1.9), 4),
            "volatility_annual": round(random.uniform(0.14, 0.48), 4),
            "sharpe_ratio": round(random.uniform(-0.2, 2.1), 4),
            "var_95": round(random.uniform(-0.055, -0.012), 4),
            "risk_level": random.choice(["LOW", "MEDIUM", "HIGH"]),
        },
        "final_signal": final_signal,
    }


def _report(data: dict) -> str:
    """Write a complete template-based investment report."""
    fundamental = data["fundamental"]
    technical = data["technical"]
    sentiment = data["sentiment"]
    risk = data["risk"]
    return f"""# Investment Report: {data['ticker']} ({data['market']})

## Executive Summary
{data['company_name']} trades at {data['price']} {data['currency']}. The consolidated recommendation is **{data['final_signal']}** based on fundamental quality, technical setup, sentiment, and risk.

## Fundamental Analysis
{fundamental['summary']} The fundamental agent assigns a **{fundamental['signal']}** signal with {fundamental['confidence']}% confidence.

## Technical Analysis
RSI is {technical['rsi']}, MACD is {technical['macd_signal']}, and the prevailing trend is {technical['trend']}. SMA 50 is {technical['sma_50']} and SMA 200 is {technical['sma_200']}. Technical signal: **{technical['signal']}**.

## Sentiment Analysis
Headline sentiment is {sentiment['bullish_pct']}% bullish, {sentiment['bearish_pct']}% bearish, and {sentiment['neutral_pct']}% neutral. Sentiment signal: **{sentiment['signal']}**.

## Risk Assessment
Beta is {risk['beta']}, annualized volatility is {risk['volatility_annual']}, Sharpe ratio is {risk['sharpe_ratio']}, and daily 95% VaR is {risk['var_95']}. Risk level is **{risk['risk_level']}**.

## Final Recommendation
The final recommendation is **{data['final_signal']}**. Investors should size positions according to volatility, valuation risk, and the mixed evidence across agents.
"""


def main() -> None:
    """Generate 80 template-based report examples from fundamentals."""
    df = pd.read_csv(INPUT_PATH)
    examples: list[dict[str, str]] = []

    for _, row in df.iterrows():
        for _ in range(EXAMPLES_PER_ROW):
            data = _agent_output(row, len(examples))
            examples.append({
                "instruction": "Generate a structured investment report using the provided analysis data.",
                "input": json.dumps(data, default=str),
                "output": _report(data),
            })

    examples = examples[:80]
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(examples, fh, indent=2)
    print(f"Saved {len(examples)} examples to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
