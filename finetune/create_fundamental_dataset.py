# python finetune/create_fundamental_dataset.py
"""Create a BUY/HOLD/SELL fundamental dataset from Yahoo Finance data."""

from __future__ import annotations

import math
from pathlib import Path

import pandas as pd
import yfinance as yf

US_TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA", "JPM", "JNJ", "XOM",
    "V", "MA", "PG", "HD", "BAC", "WMT", "DIS", "NFLX", "INTC", "AMD",
]

INDIA_TICKERS = [
    "RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ICICIBANK.NS",
    "TATAMOTORS.NS", "WIPRO.NS", "SUNPHARMA.NS", "BAJFINANCE.NS", "LT.NS",
    "SBIN.NS", "ASIANPAINT.NS", "MARUTI.NS", "TITAN.NS", "NESTLEIND.NS",
]

OUTPUT_PATH = Path("data/fundamental_dataset.csv")


def safe_float(value) -> float | None:
    try:
        number = float(value)
        return None if math.isnan(number) else number
    except (TypeError, ValueError):
        return None


def label_from_metrics(pe: float | None, roe: float | None, de: float | None, rg: float | None) -> str:
    score = 0
    if pe is not None and 5 <= pe <= 25:
        score += 1
    if roe is not None and roe > 0.15:
        score += 1
    if de is not None and de < 1.0:
        score += 1
    if rg is not None and rg > 0.1:
        score += 1
    if score >= 2:
        return "BUY"
    if score <= 0:
        return "SELL"
    return "HOLD"


def pct(value: float | None) -> str:
    return "N/A" if value is None else f"{value * 100:.1f}%"


def num(value: float | None) -> str:
    return "N/A" if value is None else f"{value:.2f}"


def build_text(ticker: str, name: str, pe: float | None, roe: float | None, de: float | None, rg: float | None) -> str:
    return (
        f"Ticker: {ticker}. Company: {name}. "
        f"P/E: {num(pe)}. ROE: {pct(roe)}. "
        f"Debt/Equity: {num(de)}. Revenue growth: {pct(rg)}."
    )


def fetch_row(ticker: str) -> dict | None:
    try:
        info = yf.Ticker(ticker).info or {}
        name = info.get("longName") or info.get("shortName") or ticker
        pe = safe_float(info.get("trailingPE"))
        roe = safe_float(info.get("returnOnEquity"))
        de = safe_float(info.get("debtToEquity"))
        rg = safe_float(info.get("revenueGrowth"))
        label = label_from_metrics(pe, roe, de, rg)
        return {
            "ticker": ticker,
            "company": name,
            "pe": pe,
            "roe": roe,
            "debt_equity": de,
            "revenue_growth": rg,
            "score_label": label,
            "label": label,
            "text": build_text(ticker, name, pe, roe, de, rg),
        }
    except Exception as exc:
        print(f"Skipping {ticker}: {exc}")
        return None


def main() -> None:
    rows = [row for ticker in US_TICKERS + INDIA_TICKERS if (row := fetch_row(ticker))]
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUTPUT_PATH, index=False)
    print(f"Saved {len(df)} rows to {OUTPUT_PATH}")
    print(df["label"].value_counts().to_string())


if __name__ == "__main__":
    main()
