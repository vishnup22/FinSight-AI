"""Foreign exchange rate utilities."""

from __future__ import annotations

import yfinance as yf

FALLBACK_USD_INR = 83.5


def fetch_usd_inr_rate() -> float:
    """
    Fetch the latest USD/INR spot rate from Yahoo Finance.

    Returns:
        Latest close price for USDINR=X, or 83.5 fallback on failure.
    """
    try:
        history = yf.Ticker("USDINR=X").history(period="2d")
        if history is None or history.empty:
            print("[currency] Warning: empty USDINR history; using fallback 83.5")
            return FALLBACK_USD_INR
        rate = float(history["Close"].iloc[-1])
        return rate
    except Exception as exc:
        print(f"[currency] Warning: fetch_usd_inr_rate failed: {exc}; using fallback 83.5")
        return FALLBACK_USD_INR
