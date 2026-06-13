"""News sentiment analysis agent using FinBERT."""

from __future__ import annotations

import os

from dotenv import load_dotenv

from agents.base_agent import BaseAgent
from tools.model_loader import load_classifier

load_dotenv()


def _map_label(label: str) -> str:
    """Map FinBERT label to bullish/bearish/neutral bucket."""
    normalized = label.lower()
    if normalized == "positive":
        return "bullish"
    if normalized == "negative":
        return "bearish"
    return "neutral"


class SentimentAgent(BaseAgent):
    """Scores headline sentiment and aggregates bullish/bearish percentages."""

    def __init__(self) -> None:
        """Load fine-tuned or base FinBERT sentiment model."""
        super().__init__("SentimentAgent")
        self.classifier = load_classifier(
            "finbert-sentiment",
            "./models/finbert-sentiment",
            os.getenv("HF_FINBERT_SENTIMENT", "your-hf-username/finbert-financial-sentiment"),
        )

        if self.classifier is None:
            from transformers import pipeline

            self.classifier = pipeline("text-classification", model="ProsusAI/finbert", device=-1)

    def run(self, state: dict) -> dict:
        """
        Classify headlines and compute aggregate sentiment signal.

        Args:
            state: Pipeline state with headlines list.

        Returns:
            State with sentiment analysis dict.
        """
        headlines = state.get("headlines", [])
        neutral_result = {
            "bullish_pct": 33.3,
            "bearish_pct": 33.3,
            "neutral_pct": 33.4,
            "top_headlines": [],
            "signal": "HOLD",
        }

        if not headlines or self.classifier is None:
            state["sentiment"] = neutral_result
            return state

        counts = {"bullish": 0, "bearish": 0, "neutral": 0}
        scored: list[tuple[str, str, float]] = []

        for headline in headlines:
            result = self.classifier(headline)[0]
            bucket = _map_label(result["label"])
            counts[bucket] += 1
            scored.append((headline, bucket, float(result["score"])))

        total = len(headlines)
        bullish_pct = round(counts["bullish"] / total * 100, 1)
        bearish_pct = round(counts["bearish"] / total * 100, 1)
        neutral_pct = round(100.0 - bullish_pct - bearish_pct, 1)

        if bullish_pct > 55:
            signal = "BUY"
        elif bearish_pct > 55:
            signal = "SELL"
        else:
            signal = "HOLD"

        bullish_headlines = [
            (text, score) for text, bucket, score in scored if bucket == "bullish"
        ]
        bullish_headlines.sort(key=lambda x: x[1], reverse=True)
        top_headlines = [text for text, _ in bullish_headlines[:3]]

        state["sentiment"] = {
            "bullish_pct": float(bullish_pct),
            "bearish_pct": float(bearish_pct),
            "neutral_pct": float(neutral_pct),
            "top_headlines": top_headlines,
            "signal": signal,
        }
        return state
