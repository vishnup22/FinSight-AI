from __future__ import annotations

from agents.base_agent import BaseAgent
from core.memory import memory
from core.model_loader import model_loader


class SentimentAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("sentiment")

    def _map_label(self, label: str) -> str:
        label = label.lower()
        if label == "positive":
            return "bullish"
        if label == "negative":
            return "bearish"
        return "neutral"

    def run(self, state: dict) -> dict:
        headlines = state.get("headlines", [])
        if not headlines:
            state["sentiment"] = {
                "bullish_pct": 0.0,
                "bearish_pct": 0.0,
                "neutral_pct": 100.0,
                "top_headlines": [],
                "signal": "HOLD",
                "headline_count": 0,
            }
            self._store_memory(state, "HOLD", 50.0)
            return state
        counts = {"bullish": 0, "bearish": 0, "neutral": 0}
        bullish_scored: list[tuple[float, str]] = []
        for headline in headlines:
            result = model_loader.classify(headline, "finbert_sentiment")
            label = self._map_label(result["label"])
            counts[label] += 1
            if label == "bullish":
                bullish_scored.append((result["score"], headline))
        total = len(headlines)
        bullish_pct = round(counts["bullish"] / total * 100, 1)
        bearish_pct = round(counts["bearish"] / total * 100, 1)
        neutral_pct = round(counts["neutral"] / total * 100, 1)
        if bullish_pct > 55:
            signal = "BUY"
        elif bearish_pct > 55:
            signal = "SELL"
        else:
            signal = "HOLD"
        top_headlines = [h for _, h in sorted(bullish_scored, reverse=True)[:3]]
        state["sentiment"] = {
            "bullish_pct": bullish_pct,
            "bearish_pct": bearish_pct,
            "neutral_pct": neutral_pct,
            "top_headlines": top_headlines,
            "signal": signal,
            "headline_count": total,
        }
        confidence = max(bullish_pct, bearish_pct, neutral_pct)
        self._store_memory(state, signal, confidence)
        return state

    def _store_memory(self, state: dict, signal: str, confidence: float) -> None:
        ticker = state.get("ticker_meta", {}).get("symbol", "UNKNOWN")
        metrics = dict(state.get("sentiment", {}))
        try:
            result = memory.store_and_recall_sync(
                ticker, self.name, signal, confidence, metrics
            )
            state.setdefault("memory", {})[self.name] = result
        except Exception as exc:
            self.log_error("memory store failed", exc)
