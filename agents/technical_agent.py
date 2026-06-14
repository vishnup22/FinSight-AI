from __future__ import annotations

import math
from typing import Optional

import pandas as pd
import pandas_ta as ta

from agents.base_agent import BaseAgent
from core.memory import memory


class TechnicalAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("technical")

    def _last(self, series) -> Optional[float]:
        if series is None or (hasattr(series, "empty") and series.empty):
            return None
        clean = series.dropna()
        if clean.empty:
            return None
        v = float(clean.iloc[-1])
        return None if math.isnan(v) else round(v, 4)

    def run(self, state: dict) -> dict:
        df = state.get("price_history")
        if df is None or not isinstance(df, pd.DataFrame) or df.empty:
            state["technical"] = {"signal": "HOLD", "error": "no price data"}
            return state

        close = df["Close"]

        # --- indicators -------------------------------------------------
        rsi_s    = ta.rsi(close, length=14)
        macd_df  = ta.macd(close, fast=12, slow=26, signal=9)
        bb_df    = ta.bbands(close, length=20, std=2)
        sma50_s  = ta.sma(close, length=50)
        sma200_s = ta.sma(close, length=200)

        rsi        = self._last(rsi_s)
        sma_50     = self._last(sma50_s)
        sma_200    = self._last(sma200_s)
        last_close = self._last(close)

        # MACD columns: MACD_12_26_9, MACDh_12_26_9, MACDs_12_26_9
        macd_line = macd_signal_line = None
        if macd_df is not None and not macd_df.empty:
            cols = macd_df.columns.tolist()
            macd_line        = self._last(macd_df[cols[0]])   # MACD line
            macd_signal_line = self._last(macd_df[cols[2]])   # signal line

        # BBands columns: BBL, BBM, BBU, BBB, BBP
        bb_upper = bb_lower = None
        if bb_df is not None and not bb_df.empty:
            cols = bb_df.columns.tolist()
            bb_lower = self._last(bb_df[cols[0]])   # BBL
            bb_upper = self._last(bb_df[cols[2]])   # BBU

        # --- labels & signal --------------------------------------------
        rsi_label  = self._rsi_label(rsi)
        macd_label = self._macd_label(macd_line, macd_signal_line)
        trend      = self._trend(last_close, sma_50, sma_200)
        signal     = self._overall_signal(rsi_label, macd_label, trend)

        state["technical"] = {
            "rsi": rsi,
            "rsi_label": rsi_label,
            "macd_line": macd_line,
            "macd_signal_line": macd_signal_line,
            "macd_label": macd_label,
            "trend": trend,
            "sma_50": sma_50,
            "sma_200": sma_200,
            "bollinger_upper": bb_upper,
            "bollinger_lower": bb_lower,
            "signal": signal,
        }
        self._store_memory(state, signal)
        return state

    # ------------------------------------------------------------------
    # Label helpers
    # ------------------------------------------------------------------

    def _rsi_label(self, rsi: Optional[float]) -> str:
        if rsi is None:
            return "neutral"
        if rsi > 70:
            return "overbought"
        if rsi < 30:
            return "oversold"
        return "neutral"

    def _macd_label(self, line: Optional[float], signal: Optional[float]) -> str:
        if line is None or signal is None:
            return "neutral"
        return "bullish" if line > signal else "bearish"

    def _trend(
        self,
        close: Optional[float],
        sma50: Optional[float],
        sma200: Optional[float],
    ) -> str:
        if close is None or sma50 is None:
            return "sideways"
        if sma200 is not None:
            if close > sma50 > sma200:
                return "strong_uptrend"
            if close < sma50 < sma200:
                return "strong_downtrend"
        if close > sma50:
            return "uptrend"
        if close < sma50:
            return "downtrend"
        return "sideways"

    def _overall_signal(self, rsi_label: str, macd_label: str, trend: str) -> str:
        bullish = (
            rsi_label != "overbought"
            and macd_label == "bullish"
            and "uptrend" in trend
        )
        bearish = (
            rsi_label != "oversold"
            and macd_label == "bearish"
            and "downtrend" in trend
        )
        if bullish:
            return "BUY"
        if bearish:
            return "SELL"
        return "HOLD"

    def _store_memory(self, state: dict, signal: str) -> None:
        ticker = state.get("ticker_meta", {}).get("symbol", "UNKNOWN")
        metrics = dict(state.get("technical", {}))
        confidence = 75.0 if signal in ("BUY", "SELL") else 55.0
        try:
            result = memory.store_and_recall_sync(ticker, self.name, signal, confidence, metrics)
            state.setdefault("memory", {})[self.name] = result
        except Exception as exc:
            self.log_error("memory store failed", exc)
