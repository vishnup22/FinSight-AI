"""Technical analysis agent using pandas-ta indicators."""

from __future__ import annotations

import pandas as pd
import pandas_ta  # noqa: F401 — registers .ta accessor on DataFrames

from agents.base_agent import BaseAgent


def _last_value(series: pd.Series | None) -> float | None:
    """Return the last non-NaN float from a series, or None."""
    if series is None or series.empty:
        return None
    value = series.iloc[-1]
    if pd.isna(value):
        return None
    return float(value)


def _rsi_signal(rsi: float | None) -> str:
    """Map RSI value to overbought/oversold/neutral label."""
    if rsi is None:
        return "neutral"
    if rsi > 70:
        return "overbought"
    if rsi < 30:
        return "oversold"
    return "neutral"


def _macd_signal(macd_line: float | None, signal_line: float | None) -> str:
    """Determine MACD bullish/bearish state."""
    if macd_line is None or signal_line is None:
        return "bearish"
    return "bullish" if macd_line > signal_line else "bearish"


def _trend_signal(
    close: float | None,
    sma50: float | None,
    sma200: float | None,
) -> str:
    """Classify price trend relative to moving averages."""
    if close is None or sma50 is None or sma200 is None:
        return "sideways"
    if close > sma50 > sma200:
        return "strong_uptrend"
    if close > sma50:
        return "uptrend"
    if close < sma50 < sma200:
        return "strong_downtrend"
    if close < sma50:
        return "downtrend"
    return "sideways"


def _overall_signal(rsi_label: str, macd_label: str, trend: str) -> str:
    """Combine indicator signals into BUY/HOLD/SELL."""
    rsi_not_overbought = rsi_label != "overbought"
    rsi_not_oversold = rsi_label != "oversold"
    macd_bullish = macd_label == "bullish"
    macd_bearish = macd_label == "bearish"
    trend_up = "up" in trend
    trend_down = "down" in trend

    if rsi_not_overbought and macd_bullish and trend_up:
        return "BUY"
    if rsi_not_oversold and macd_bearish and trend_down:
        return "SELL"
    return "HOLD"


class TechnicalAgent(BaseAgent):
    """Computes technical indicators and derives a trading signal."""

    def __init__(self) -> None:
        super().__init__("TechnicalAgent")

    def run(self, state: dict) -> dict:
        """
        Analyze price history with RSI, MACD, Bollinger Bands, and SMAs.

        Args:
            state: Pipeline state with price_history DataFrame.

        Returns:
            State with technical analysis dict.
        """
        df = state.get("price_history")
        empty_result = {
            "rsi": None,
            "macd_signal": "bearish",
            "trend": "sideways",
            "sma_50": None,
            "sma_200": None,
            "bollinger_upper": None,
            "bollinger_lower": None,
            "signal": "HOLD",
        }

        if df is None or not isinstance(df, pd.DataFrame) or len(df) == 0:
            state["technical"] = empty_result
            return state

        work = df.copy()
        work.ta.rsi(length=14, append=True)
        work.ta.macd(fast=12, slow=26, signal=9, append=True)
        work.ta.bbands(length=20, std=2, append=True)
        work.ta.sma(length=50, append=True)
        work.ta.sma(length=200, append=True)

        rsi = _last_value(work.get("RSI_14"))
        macd_line = _last_value(work.get("MACD_12_26_9"))
        macd_sig = _last_value(work.get("MACDs_12_26_9"))
        bb_upper = _last_value(work.get("BBU_20_2.0"))
        bb_lower = _last_value(work.get("BBL_20_2.0"))
        sma50 = _last_value(work.get("SMA_50"))
        sma200 = _last_value(work.get("SMA_200"))
        close = _last_value(work["Close"])

        rsi_label = _rsi_signal(rsi)
        macd_label = _macd_signal(macd_line, macd_sig)
        trend = _trend_signal(close, sma50, sma200)
        signal = _overall_signal(rsi_label, macd_label, trend)

        state["technical"] = {
            "rsi": rsi,
            "macd_signal": macd_label,
            "trend": trend,
            "sma_50": sma50,
            "sma_200": sma200,
            "bollinger_upper": bb_upper,
            "bollinger_lower": bb_lower,
            "signal": signal,
        }
        return state
