from __future__ import annotations

import math
from typing import Optional

from agents.base_agent import BaseAgent
from core.explainer import explainer
from core.memory import memory
from core.model_loader import model_loader


class FundamentalAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("fundamental")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _safe_float(self, value) -> Optional[float]:
        try:
            f = float(value)
            return None if math.isnan(f) else f
        except (TypeError, ValueError):
            return None

    def _pct_str(self, value: Optional[float]) -> str:
        return f"{value * 100:.1f}" if value is not None else "N/A"

    # ------------------------------------------------------------------
    # Core
    # ------------------------------------------------------------------

    def run(self, state: dict) -> dict:
        info = state.get("info", {})
        meta = state.get("ticker_meta", {})
        name = info.get("longName") or info.get("shortName") or meta.get("symbol", "Unknown")

        pe  = self._safe_float(info.get("trailingPE"))
        roe = self._safe_float(info.get("returnOnEquity"))
        de  = self._safe_float(info.get("debtToEquity"))
        rg  = self._safe_float(info.get("revenueGrowth"))
        gm  = self._safe_float(info.get("grossMargins"))
        om  = self._safe_float(info.get("operatingMargins"))

        text = (
            f"Company: {name}. "
            f"P/E: {pe if pe is not None else 'N/A'}. "
            f"ROE: {self._pct_str(roe)}%. "
            f"Debt/Equity: {de if de is not None else 'N/A'}. "
            f"Revenue growth: {self._pct_str(rg)}%."
        )

        if model_loader.model_status().get("finbert_signal"):
            result = model_loader.classify(text, "finbert_signal")
            raw_label = result["label"].upper()
            signal = raw_label if raw_label in ("BUY", "HOLD", "SELL") else "HOLD"
            confidence = round(result["score"] * 100, 1)
        else:
            signal, confidence = self._rule_signal(pe, roe, de, rg)

        explanation = explainer.explain_signal(text)

        state["fundamental"] = {
            "pe_ratio": pe,
            "roe": round(roe * 100, 2) if roe is not None else None,
            "debt_equity": de,
            "revenue_growth": round(rg * 100, 2) if rg is not None else None,
            "gross_margin": round(gm * 100, 2) if gm is not None else None,
            "operating_margin": round(om * 100, 2) if om is not None else None,
            "signal": signal,
            "confidence": confidence,
            "summary": text,
            "explanation": explanation,
        }
        self._store_memory(state, signal, confidence)
        return state

    def _rule_signal(self, pe, roe, de, rg) -> tuple[str, float]:
        score = 0
        if pe  is not None and 5 <= pe <= 25:  score += 1
        if roe is not None and roe > 0.15:      score += 1
        if de  is not None and de < 1.0:        score += 1
        if rg  is not None and rg > 0.10:       score += 1

        if score >= 3:
            return "BUY", 70.0
        if score <= 1:
            return "SELL", 70.0
        return "HOLD", 70.0

    def _store_memory(self, state: dict, signal: str, confidence: float) -> None:
        ticker = state.get("ticker_meta", {}).get("symbol", "UNKNOWN")
        metrics = dict(state.get("fundamental", {}))
        try:
            result = memory.store_and_recall_sync(ticker, self.name, signal, confidence, metrics)
            state.setdefault("memory", {})[self.name] = result
        except Exception as exc:
            self.log_error("memory store failed", exc)
