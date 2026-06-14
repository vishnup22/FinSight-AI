# Run locally: python finetune/create_forward_return_dataset.py
# Creates a production-oriented signal dataset labelled from future excess returns.
"""Create BUY/HOLD/SELL labels from historical forward returns."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import yfinance as yf

US_TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA", "JPM", "JNJ", "XOM",
    "WMT", "V", "MA", "HD", "BAC", "PFE", "KO", "PEP", "COST", "AVGO",
]
INDIA_TICKERS = [
    "RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ICICIBANK.NS",
    "WIPRO.NS", "SUNPHARMA.NS", "BAJFINANCE.NS", "LT.NS", "SBIN.NS",
]
OUTPUT_PATH = Path("./data/signal_forward_return_dataset.csv")
YEARS = "5y"
LOOKBACK_DAYS = 63
FORWARD_DAYS = 63
STEP_DAYS = 21
BUY_EXCESS_RETURN = 0.10
SELL_EXCESS_RETURN = -0.10


def _benchmark_for(ticker: str) -> str:
    """Return market benchmark ticker for excess return labels."""
    if ticker.endswith(".NS") or ticker.endswith(".BO"):
        return "^NSEI"
    return "^GSPC"


def _safe_float(value: object) -> float | None:
    """Convert values to float when available."""
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _label(excess_return: float) -> str:
    """Map future benchmark-adjusted return to BUY/HOLD/SELL."""
    if excess_return > BUY_EXCESS_RETURN:
        return "BUY"
    if excess_return < SELL_EXCESS_RETURN:
        return "SELL"
    return "HOLD"


def _pct(value: float | None) -> str:
    """Format decimal percentage values."""
    if value is None:
        return "N/A"
    return f"{value * 100:.1f}%"


def _metric(value: float | None) -> str:
    """Format scalar values."""
    if value is None:
        return "N/A"
    return f"{value:.2f}"


def _info_text(ticker: str, info: dict, trailing_return: float, volatility: float, benchmark_return: float) -> str:
    """Build model input text from fundamentals and recent market behavior."""
    name = info.get("shortName") or info.get("longName") or ticker
    pe = _safe_float(info.get("trailingPE"))
    roe = _safe_float(info.get("returnOnEquity"))
    de = _safe_float(info.get("debtToEquity"))
    rg = _safe_float(info.get("revenueGrowth"))
    return (
        f"Company: {name}. Ticker: {ticker}. P/E: {_metric(pe)}. ROE: {_pct(roe)}. "
        f"Debt/Equity: {_metric(de)}. Revenue growth: {_pct(rg)}. "
        f"Recent {LOOKBACK_DAYS}-day return: {_pct(trailing_return)}. "
        f"Benchmark {LOOKBACK_DAYS}-day return: {_pct(benchmark_return)}. "
        f"Recent volatility: {_pct(volatility)}."
    )


def _history(ticker: str) -> pd.DataFrame:
    """Fetch daily close history for a ticker."""
    try:
        data = yf.Ticker(ticker).history(period=YEARS, auto_adjust=True)
        if data is None or data.empty:
            return pd.DataFrame()
        return data[["Close"]].dropna()
    except Exception as exc:
        print(f"Skipping {ticker}: history fetch failed: {exc}")
        return pd.DataFrame()


def _rows_for_ticker(ticker: str) -> list[dict]:
    """Create labelled training rows for one ticker."""
    stock = _history(ticker)
    benchmark = _history(_benchmark_for(ticker))
    if stock.empty or benchmark.empty:
        return []

    aligned = pd.concat([stock["Close"], benchmark["Close"]], axis=1, join="inner")
    aligned.columns = ["stock", "benchmark"]
    if len(aligned) < LOOKBACK_DAYS + FORWARD_DAYS + 1:
        return []

    try:
        info = yf.Ticker(ticker).info or {}
    except Exception:
        info = {}

    rows: list[dict] = []
    for idx in range(LOOKBACK_DAYS, len(aligned) - FORWARD_DAYS, STEP_DAYS):
        current = aligned.iloc[idx]
        past = aligned.iloc[idx - LOOKBACK_DAYS]
        future = aligned.iloc[idx + FORWARD_DAYS]

        trailing_return = float(current["stock"] / past["stock"] - 1)
        benchmark_trailing = float(current["benchmark"] / past["benchmark"] - 1)
        future_return = float(future["stock"] / current["stock"] - 1)
        benchmark_future = float(future["benchmark"] / current["benchmark"] - 1)
        excess_return = future_return - benchmark_future
        volatility = float(aligned["stock"].pct_change().iloc[idx - LOOKBACK_DAYS:idx].std() * (252 ** 0.5))

        rows.append({
            "ticker": ticker,
            "date": str(aligned.index[idx].date()),
            "future_return_3m": future_return,
            "benchmark_return_3m": benchmark_future,
            "excess_return_3m": excess_return,
            "label": _label(excess_return),
            "text": _info_text(ticker, info, trailing_return, volatility, benchmark_trailing),
        })
    return rows


def main() -> None:
    """Create and save the forward-return signal dataset."""
    rows: list[dict] = []
    for ticker in US_TICKERS + INDIA_TICKERS:
        ticker_rows = _rows_for_ticker(ticker)
        rows.extend(ticker_rows)
        print(f"{ticker}: {len(ticker_rows)} rows")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUTPUT_PATH, index=False)
    print(f"Saved {len(df)} rows to {OUTPUT_PATH}")
    if not df.empty:
        print("\nClass distribution:")
        print(df["label"].value_counts().to_string())


if __name__ == "__main__":
    main()
