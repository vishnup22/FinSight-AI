from __future__ import annotations

import json
import random
from pathlib import Path

import pandas as pd

INPUT_PATH = Path("data/fundamental_dataset.csv")

OUTPUT_PATH = Path("data/report_dataset.json")

EXAMPLE_COUNT = 80

random.seed(42)


def choice_by_anchor(anchor: str) -> str:
    if anchor == "BUY":
        return random.choices(["BUY", "HOLD", "SELL"], weights=[0.55, 0.35, 0.1], k=1)[
            0
        ]
    if anchor == "SELL":
        return random.choices(["BUY", "HOLD", "SELL"], weights=[0.1, 0.35, 0.55], k=1)[
            0
        ]
    return random.choices(["BUY", "HOLD", "SELL"], weights=[0.25, 0.5, 0.25], k=1)[0]


def majority(signals: list[str]) -> str:
    counts = {signal: signals.count(signal) for signal in ("BUY", "HOLD", "SELL")}
    return max(counts, key=counts.get)


def synthetic_state(row: pd.Series) -> dict:
    ticker = row.get("ticker", f"SYN{random.randint(100, 999)}")
    company = row.get("company", ticker)
    market = "US" if "." not in ticker else "NSE"
    currency = "USD" if market == "US" else "INR"
    fundamental_signal = row["label"]
    technical_signal = choice_by_anchor(fundamental_signal)
    sentiment_signal = choice_by_anchor(fundamental_signal)
    risk_signal = random.choice(["HOLD", "HOLD", "SELL"])
    final_signal = majority([fundamental_signal, technical_signal, sentiment_signal])
    bullish_pct = round(random.uniform(25, 75), 1)
    bearish_pct = round(random.uniform(10, 55), 1)
    neutral_pct = round(max(0.0, 100 - bullish_pct - bearish_pct), 1)
    return {
        "ticker_meta": {
            "symbol": ticker,
            "market": market,
            "currency": currency,
            "benchmark": "^GSPC" if market == "US" else "^NSEI",
        },
        "company": company,
        "price": round(random.uniform(25, 900), 2),
        "fundamental": {
            "pe_ratio": round(random.uniform(6, 48), 2),
            "roe": round(random.uniform(3, 38), 2),
            "debt_equity": round(random.uniform(0.05, 2.75), 2),
            "revenue_growth": round(random.uniform(-15, 35), 2),
            "gross_margin": round(random.uniform(18, 78), 2),
            "operating_margin": round(random.uniform(5, 42), 2),
            "signal": fundamental_signal,
            "confidence": round(random.uniform(58, 94), 1),
            "summary": row["text"],
        },
        "technical": {
            "rsi": round(random.uniform(24, 78), 2),
            "macd_label": random.choice(["bullish", "bearish", "neutral"]),
            "trend": random.choice(
                ["strong_uptrend", "uptrend", "sideways", "downtrend"]
            ),
            "sma_50": round(random.uniform(20, 850), 2),
            "sma_200": round(random.uniform(20, 820), 2),
            "signal": technical_signal,
        },
        "sentiment": {
            "bullish_pct": bullish_pct,
            "bearish_pct": bearish_pct,
            "neutral_pct": neutral_pct,
            "headline_count": random.randint(8, 40),
            "top_headlines": [
                f"{company} outlook reviewed after latest earnings update",
                f"Analysts debate growth and valuation for {ticker}",
            ],
            "signal": sentiment_signal,
        },
        "risk": {
            "beta": round(random.uniform(0.45, 2.1), 4),
            "volatility_annual": round(random.uniform(0.12, 0.55), 4),
            "sharpe_ratio": round(random.uniform(-0.4, 2.4), 4),
            "var_95": round(random.uniform(-0.065, -0.01), 4),
            "fx_risk": market != "US",
            "risk_level": random.choice(["LOW", "MEDIUM", "HIGH"]),
            "signal": risk_signal,
        },
        "rag_context": {
            "key_risks": random.choice(
                [
                    "Margin pressure and competitive intensity are the main risks.",
                    "Regulatory change and demand cyclicality could affect results.",
                    "Execution risk remains important as the company expands.",
                ]
            ),
            "growth_drivers": random.choice(
                [
                    "Product innovation, operating leverage, and international demand.",
                    "Premiumization, cost discipline, and market share gains.",
                    "Cloud adoption, digital transformation, and recurring revenue.",
                ]
            ),
        },
        "final_signal": final_signal,
    }


def report_from_state(state: dict) -> str:
    meta = state["ticker_meta"]
    fund = state["fundamental"]
    tech = state["technical"]
    sent = state["sentiment"]
    risk = state["risk"]
    rag = state["rag_context"]
    ticker = meta["symbol"]
    return f"# Investment Report: {ticker}\n\n## Executive Summary\n- **Ticker**: {ticker} ({meta['market']})\n- **Currency**: {meta['currency']}\n- **Current Price**: {state['price']}\n- **Recommendation**: **{state['final_signal']}**\n- The recommendation reflects fundamentals, technical momentum, sentiment, risk, and document context.\n\n## Fundamental Analysis\n- **P/E Ratio**: {fund['pe_ratio']}\n- **Return on Equity**: {fund['roe']}%\n- **Debt/Equity**: {fund['debt_equity']}\n- **Revenue Growth**: {fund['revenue_growth']}%\n- **Gross Margin**: {fund['gross_margin']}%\n- **Operating Margin**: {fund['operating_margin']}%\n- **Signal**: {fund['signal']} (Confidence: {fund['confidence']}%)\n- {fund['summary']}\n\n## Technical Analysis\n- **RSI (14)**: {tech['rsi']}\n- **MACD**: {tech['macd_label']}\n- **Trend**: {tech['trend']}\n- **SMA 50**: {tech['sma_50']}\n- **SMA 200**: {tech['sma_200']}\n- **Signal**: {tech['signal']}\n\n## Sentiment Analysis\n- **Bullish**: {sent['bullish_pct']}%\n- **Bearish**: {sent['bearish_pct']}%\n- **Neutral**: {sent['neutral_pct']}%\n- **Headlines Analyzed**: {sent['headline_count']}\n- **Top Headline**: {sent['top_headlines'][0]}\n- **Signal**: {sent['signal']}\n\n## Risk Assessment\n- **Beta**: {risk['beta']}\n- **Annual Volatility**: {risk['volatility_annual']}\n- **Sharpe Ratio**: {risk['sharpe_ratio']}\n- **VaR (95%, 1-day)**: {risk['var_95']}\n- **FX Risk**: {('Yes' if risk['fx_risk'] else 'No')}\n- **Risk Level**: {risk['risk_level']}\n\n## Document Context\n- **Key Risks**: {rag['key_risks']}\n- **Growth Drivers**: {rag['growth_drivers']}\n\n## Final Recommendation\n**{state['final_signal']}** - Investors should weigh valuation, trend quality, sentiment, and risk before sizing a position.\n"


def main() -> None:
    df = pd.read_csv(INPUT_PATH)
    examples = []
    for _ in range(EXAMPLE_COUNT):
        row = df.sample(n=1, random_state=random.randint(0, 1000000)).iloc[0]
        state = synthetic_state(row)
        examples.append(
            {
                "instruction": "Generate a full markdown investment report from the supplied multi-agent analysis.",
                "input": json.dumps(state, default=str),
                "output": report_from_state(state),
            }
        )
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8") as file:
        json.dump(examples, file, indent=2)
    print(f"Saved {len(examples)} examples to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
