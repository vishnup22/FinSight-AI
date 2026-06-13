"""Fundamental analysis agent using FinBERT or rule-based scoring."""

from __future__ import annotations

import os

from dotenv import load_dotenv

from agents.base_agent import BaseAgent
from tools.model_loader import load_classifier

load_dotenv()


def _safe_float(value: object, default: float | None = None) -> float | None:
    """Convert value to float, returning default when missing or invalid."""
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _format_pct(value: float | None) -> str:
    """Format a ratio as percentage string for summaries."""
    if value is None:
        return "N/A"
    return f"{value * 100:.1f}"


def build_fundamental_summary(
    name: str,
    pe: float | None,
    roe: float | None,
    de: float | None,
    rg: float | None,
    gm: float | None,
) -> str:
    """
    Build the canonical fundamental text summary for model input.

    Args:
        name: Company name.
        pe: P/E ratio.
        roe: Return on equity (decimal).
        de: Debt to equity ratio.
        rg: Revenue growth (decimal).
        gm: Gross margin (decimal).

    Returns:
        Formatted summary string.
    """
    pe_str = f"{pe:.2f}" if pe is not None else "N/A"
    roe_str = _format_pct(roe)
    de_str = f"{de:.2f}" if de is not None else "N/A"
    rg_str = _format_pct(rg)
    gm_str = _format_pct(gm)
    return (
        f"Company: {name}. P/E ratio: {pe_str}. Return on equity: {roe_str}%. "
        f"Debt to equity: {de_str}. Revenue growth: {rg_str}%. Gross margin: {gm_str}%."
    )


def rule_based_signal(
    pe: float | None,
    roe: float | None,
    de: float | None,
    revenue_growth: float | None,
) -> tuple[str, float]:
    """
    Apply rule-based BUY/HOLD/SELL scoring from fundamental metrics.

    Args:
        pe: P/E ratio.
        roe: Return on equity (decimal).
        de: Debt to equity ratio.
        revenue_growth: Revenue growth (decimal).

    Returns:
        Tuple of (signal, confidence).
    """
    score = 0
    if pe is not None:
        if 5 <= pe <= 25:
            score += 1
        elif pe > 40:
            score -= 1
    if roe is not None and roe > 0.15:
        score += 1
    if de is not None and de < 1.0:
        score += 1
    if revenue_growth is not None and revenue_growth > 0.1:
        score += 1

    if score >= 2:
        signal = "BUY"
    elif score <= 0:
        signal = "SELL"
    else:
        signal = "HOLD"
    return signal, 70.0


class FundamentalAgent(BaseAgent):
    """Evaluates company fundamentals and produces a trading signal."""

    def __init__(self) -> None:
        """Load optional fine-tuned FinBERT signal classifier."""
        super().__init__("FundamentalAgent")
        self.classifier = load_classifier(
            "finbert-signal",
            "./models/finbert-signal",
            os.getenv("HF_FINBERT_SIGNAL", "your-hf-username/finbert-investment-signal"),
        )
        self.use_model = self.classifier is not None

    def run(self, state: dict) -> dict:
        """
        Compute fundamental metrics and trading signal.

        Args:
            state: Pipeline state with info dict populated.

        Returns:
            State with fundamental analysis dict.
        """
        info = state.get("info", {})
        name = info.get("shortName") or info.get("longName") or state["ticker_meta"]["symbol"]

        pe = _safe_float(info.get("trailingPE"))
        roe = _safe_float(info.get("returnOnEquity"))
        de = _safe_float(info.get("debtToEquity"))
        revenue_growth = _safe_float(info.get("revenueGrowth"))
        gross_margin = _safe_float(info.get("grossMargins"))
        operating_margin = _safe_float(info.get("operatingMargins"))

        summary = build_fundamental_summary(name, pe, roe, de, revenue_growth, gross_margin)

        if self.use_model and self.classifier is not None:
            result = self.classifier(summary)[0]
            label = result["label"].upper()
            if label in ("BUY", "HOLD", "SELL"):
                signal = label
            else:
                signal_map = {"LABEL_0": "BUY", "LABEL_1": "HOLD", "LABEL_2": "SELL"}
                signal = signal_map.get(label, "HOLD")
            confidence = float(result["score"]) * 100.0
        else:
            signal, confidence = rule_based_signal(pe, roe, de, revenue_growth)

        state["fundamental"] = {
            "pe_ratio": float(pe) if pe is not None else None,
            "roe": float(roe * 100) if roe is not None else None,
            "debt_equity": float(de) if de is not None else None,
            "revenue_growth": float(revenue_growth * 100) if revenue_growth is not None else None,
            "gross_margin": float(gross_margin * 100) if gross_margin is not None else None,
            "operating_margin": float(operating_margin * 100) if operating_margin is not None else None,
            "signal": signal,
            "confidence": float(confidence),
            "summary": summary,
        }
        return state
