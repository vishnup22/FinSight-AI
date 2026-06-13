# Run locally: python finetune/create_fundamental_dataset.py
# Then upload data/fundamental_dataset.csv to Colab manually or via Drive
"""Create a labelled fundamental dataset for signal fine-tuning."""

from __future__ import annotations

from pathlib import Path

import yfinance as yf
import pandas as pd

US_TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA", "JPM", "JNJ", "XOM",
]

INDIA_TICKERS = [
    "RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ICICIBANK.NS",
    "TATAMOTORS.NS", "WIPRO.NS", "SUNPHARMA.NS", "BAJFINANCE.NS", "LT.NS",
]

OUTPUT_PATH = Path("./data/fundamental_dataset.csv")


def _safe_float(value: object) -> float | None:
    """Convert yfinance value to float or None."""
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _format_pct(value: float | None) -> str:
    """Format a decimal ratio as a percentage string."""
    if value is None:
        return "N/A"
    return f"{value * 100:.1f}"


def _format_number(value: float | None) -> str:
    """Format a numeric metric for dataset text."""
    if value is None:
        return "N/A"
    return f"{value:.2f}"


def _build_text(name: str, pe: float | None, roe: float | None, de: float | None, rg: float | None) -> str:
    """Build the requested fundamental text string."""
    pe_str = f"{pe:.2f}" if pe is not None else "N/A"
    return (
        f"Company: {name}. P/E: {pe_str}. ROE: {_format_pct(roe)}%. "
        f"Debt/Equity: {_format_number(de)}. Revenue growth: {_format_pct(rg)}%."
    )


def _rule_label(pe, roe, de, revenue_growth) -> str:
    """Apply rule-based BUY/HOLD/SELL labelling."""
    score = 0
    if pe is not None and 5 <= pe <= 25:
        score += 1
    if roe is not None and roe > 0.15:
        score += 1
    if de is not None and de < 1.0:
        score += 1
    if revenue_growth is not None and revenue_growth > 0.1:
        score += 1
    if score >= 2:
        return "BUY"
    if score <= 0:
        return "SELL"
    return "HOLD"


def main() -> None:
    """Fetch tickers, label fundamentals, and save CSV dataset."""
    rows: list[dict[str, str]] = []
    all_tickers = US_TICKERS + INDIA_TICKERS

    for ticker in all_tickers:
        try:
            info = yf.Ticker(ticker).info or {}
            name = info.get("shortName") or info.get("longName") or ticker
            pe = _safe_float(info.get("trailingPE"))
            roe = _safe_float(info.get("returnOnEquity"))
            de = _safe_float(info.get("debtToEquity"))
            rg = _safe_float(info.get("revenueGrowth"))
            text = _build_text(name, pe, roe, de, rg)
            label = _rule_label(pe, roe, de, rg)
            rows.append({"text": text, "label": label})
        except Exception as exc:
            print(f"Skipping {ticker}: {exc}")
            continue

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUTPUT_PATH, index=False)
    print(f"Saved {len(df)} rows to {OUTPUT_PATH}")
    print("\nClass distribution:")
    print(df["label"].value_counts().to_string())


if __name__ == "__main__":
    main()
