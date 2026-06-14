from __future__ import annotations

import json
from typing import Optional

from agents.base_agent import BaseAgent
from core.llm_judge import judge
from core.model_loader import model_loader


class ReportAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("report")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _fmt(self, value, pct: bool = False, decimals: int = 2) -> str:
        if value is None:
            return "N/A"
        try:
            f = float(value)
            return f"{f:.{decimals}f}{'%' if pct else ''}"
        except (TypeError, ValueError):
            return str(value)

    def _majority_vote(self, signals: list[str]) -> tuple[str, str]:
        counts = {"BUY": 0, "HOLD": 0, "SELL": 0}
        for s in signals:
            counts[s] = counts.get(s, 0) + 1
        winner = max(counts, key=lambda k: counts[k])
        n = len(signals)
        rationale = (
            f"{counts['BUY']} of {n} agents signal BUY, "
            f"{counts['HOLD']} HOLD, {counts['SELL']} SELL."
        )
        return winner, rationale

    # ------------------------------------------------------------------
    # Core
    # ------------------------------------------------------------------

    def run(self, state: dict) -> dict:
        ticker = state.get("ticker_meta", {}).get("symbol", "UNKNOWN")
        data = self._assemble(state)

        if model_loader.model_status().get("phi35_report"):
            report = self._model_report(ticker, data, state)
        else:
            report = self._template_report(ticker, state)

        state["report"] = report
        state["report_evaluation"] = judge.evaluate_report(report, state)
        return state

    def _assemble(self, state: dict) -> dict:
        return {
            "ticker_meta": state.get("ticker_meta", {}),
            "query": state.get("query", ""),
            "fundamental": state.get("fundamental", {}),
            "technical": state.get("technical", {}),
            "sentiment": state.get("sentiment", {}),
            "risk": state.get("risk", {}),
        }

    # ------------------------------------------------------------------
    # Model-based report (Phi-3.5 format)
    # ------------------------------------------------------------------

    def _model_report(self, ticker: str, data: dict, state: dict) -> str:
        rag = state.get("rag_context") or {}
        rag_section = (
            f"\n\nDocument Context:\n{json.dumps(rag, default=str, indent=2)}" if rag else ""
        )

        prompt = (
            "<|system|>\nYou are a professional financial analyst.<|end|>\n"
            f"<|user|>\nGenerate an investment report for {ticker}.\n"
            f"Data: {json.dumps(data, default=str, indent=2)}"
            f"{rag_section}<|end|>\n"
            "<|assistant|>\n"
        )
        generated = model_loader.generate(prompt)
        marker = "<|assistant|>"
        text = generated.split(marker)[-1].strip() if marker in generated else generated.strip()
        return text or self._template_report(ticker, state)

    # ------------------------------------------------------------------
    # Template fallback — all 6 sections, real values, majority vote
    # ------------------------------------------------------------------

    def _template_report(self, ticker: str, state: dict) -> str:
        fund = state.get("fundamental", {})
        tech = state.get("technical", {})
        sent = state.get("sentiment", {})
        risk = state.get("risk", {})
        meta = state.get("ticker_meta", {})

        signals = [
            fund.get("signal", "HOLD"),
            tech.get("signal", "HOLD"),
            sent.get("signal", "HOLD"),
        ]
        final_signal, rationale = self._majority_vote(signals)

        price: Optional[float] = None
        ph = state.get("price_history")
        if ph is not None and not ph.empty:
            price = float(ph["Close"].iloc[-1])

        top_headline = (sent.get("top_headlines") or [""])[0]

        return f"""# Investment Report: {ticker}

## Executive Summary
- **Ticker**: {ticker} ({meta.get("market", "US")})
- **Currency**: {meta.get("currency", "USD")}
- **Current Price**: {self._fmt(price)}
- **Recommendation**: **{final_signal}**
- {rationale}

## Fundamental Analysis
- **P/E Ratio**: {self._fmt(fund.get("pe_ratio"))}
- **Return on Equity**: {self._fmt(fund.get("roe"), pct=True)}
- **Debt/Equity**: {self._fmt(fund.get("debt_equity"))}
- **Revenue Growth**: {self._fmt(fund.get("revenue_growth"), pct=True)}
- **Gross Margin**: {self._fmt(fund.get("gross_margin"), pct=True)}
- **Operating Margin**: {self._fmt(fund.get("operating_margin"), pct=True)}
- **Signal**: {fund.get("signal", "N/A")} (Confidence: {self._fmt(fund.get("confidence"))}%)

## Technical Analysis
- **RSI (14)**: {self._fmt(tech.get("rsi"))} ({tech.get("rsi_label", "N/A")})
- **MACD**: {tech.get("macd_label", "N/A")}
- **Trend**: {tech.get("trend", "N/A")}
- **SMA 50**: {self._fmt(tech.get("sma_50"))}
- **SMA 200**: {self._fmt(tech.get("sma_200"))}
- **Signal**: {tech.get("signal", "N/A")}

## Sentiment Analysis
- **Bullish**: {self._fmt(sent.get("bullish_pct"), pct=True)}
- **Bearish**: {self._fmt(sent.get("bearish_pct"), pct=True)}
- **Neutral**: {self._fmt(sent.get("neutral_pct"), pct=True)}
- **Headlines Analyzed**: {sent.get("headline_count", 0)}
- **Top Headline**: {top_headline or "N/A"}
- **Signal**: {sent.get("signal", "N/A")}

## Risk Assessment
- **Beta**: {self._fmt(risk.get("beta"))}
- **Annual Volatility**: {self._fmt(risk.get("volatility_annual"), pct=True)}
- **Sharpe Ratio**: {self._fmt(risk.get("sharpe_ratio"))}
- **VaR (95%, 1-day)**: {self._fmt(risk.get("var_95"), pct=True)}
- **FX Risk**: {"Yes" if risk.get("fx_risk") else "No"}
- **Risk Level**: {risk.get("risk_level", "N/A")}

## Final Recommendation
**{final_signal}** — {rationale}
"""
