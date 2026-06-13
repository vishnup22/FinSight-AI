"""Investment report generation agent using Phi or template fallback."""

from __future__ import annotations

import json
import os

from dotenv import load_dotenv

from agents.base_agent import BaseAgent
from tools.model_loader import load_generator

load_dotenv()


def _fmt(value: object, pct: bool = False, decimals: int = 2) -> str:
    """Format numeric values for reports; None becomes N/A."""
    if value is None:
        return "N/A"
    try:
        num = float(value)
        if pct:
            return f"{num:.{decimals}f}"
        return f"{num:.{decimals}f}"
    except (TypeError, ValueError):
        return str(value)


def _majority_vote(signals: list[str]) -> tuple[str, str]:
    """
    Determine final signal by majority vote among agent signals.

    Args:
        signals: List of BUY/HOLD/SELL strings.

    Returns:
        Tuple of (final_signal, rationale sentence).
    """
    counts = {"BUY": 0, "HOLD": 0, "SELL": 0}
    for sig in signals:
        if sig in counts:
            counts[sig] += 1
    final = max(counts, key=counts.get)
    dominant = max(counts, key=counts.get)
    factor_map = {
        "BUY": "positive alignment across fundamental, technical, and sentiment views",
        "HOLD": "mixed signals suggesting a wait-and-see approach",
        "SELL": "weakness across multiple analysis dimensions",
    }
    rationale = (
        f"The {dominant} recommendation reflects {factor_map.get(final, 'consolidated agent outputs')}."
    )
    return final, rationale


def assemble_report_data(state: dict) -> dict:
    """
    Collect all agent outputs into a serialisable dict for report generation.

    Args:
        state: Full pipeline state.

    Returns:
        Dict of analysis data for prompts and templates.
    """
    info = state.get("info", {})
    fundamental = state.get("fundamental", {})
    technical = state.get("technical", {})
    sentiment = state.get("sentiment", {})
    risk = state.get("risk", {})
    meta = state["ticker_meta"]

    price = None
    ph = state.get("price_history")
    if ph is not None and len(ph) > 0:
        price = float(ph["Close"].iloc[-1])

    return {
        "ticker": meta["symbol"],
        "market": meta["market"],
        "currency": meta["currency"],
        "query": state.get("query", ""),
        "company_name": info.get("shortName") or info.get("longName") or meta["symbol"],
        "price": price,
        "fundamental": fundamental,
        "technical": technical,
        "sentiment": sentiment,
        "risk": risk,
    }


IM_END = "<|" + "im_end" + "|>"


def build_chatml_prompt(data: dict) -> str:
    """
    Build ChatML-formatted prompt for report generation.

    Args:
        data: Analysis data dict.

    Returns:
        Full prompt string ending with assistant turn opener.
    """
    ticker = data["ticker"]
    market = data["market"]
    payload = json.dumps(data, indent=2, default=str)
    return (
        "<|im_start|>system\n"
        "You are a professional investment analyst writing reports for retail investors.\n"
        f"{IM_END}\n"
        "<|im_start|>user\n"
        f"Generate a structured investment report for {ticker} ({market} market).\n\n"
        f"ANALYSIS DATA:\n{payload}\n\n"
        "Write sections: Executive Summary, Fundamental Analysis, Technical Analysis,\n"
        "Sentiment Analysis, Risk Assessment, Final Recommendation.\n"
        "Use specific numbers. Be concise but complete.\n"
        f"{IM_END}\n"
        "<|im_start|>assistant\n"
    )


def build_template_report(state: dict, data: dict) -> str:
    """
    Generate a markdown report without a language model.

    Args:
        state: Full pipeline state.
        data: Assembled analysis data dict.

    Returns:
        Complete markdown investment report string.
    """
    meta = state["ticker_meta"]
    fundamental = data.get("fundamental", {})
    technical = data.get("technical", {})
    sentiment = data.get("sentiment", {})
    risk = data.get("risk", {})

    ticker = meta["symbol"]
    market = meta["market"]
    currency = meta["currency"]
    company = data.get("company_name") or ticker
    price = data.get("price")

    fund_sig = fundamental.get("signal", "HOLD")
    tech_sig = technical.get("signal", "HOLD")
    sent_sig = sentiment.get("signal", "HOLD")
    final_signal, rationale = _majority_vote([fund_sig, tech_sig, sent_sig])

    rsi = technical.get("rsi")
    rsi_label = "overbought" if rsi and rsi > 70 else ("oversold" if rsi and rsi < 30 else "neutral")

    headline = "N/A"
    top = sentiment.get("top_headlines", [])
    if top:
        headline = top[0]

    fx_note = ""
    if risk.get("fx_risk"):
        fx_note = "- **FX Risk:** Exposure to INR/USD exchange rate fluctuations."

    vol_pct = _fmt(risk.get("volatility_annual", 0) * 100 if risk.get("volatility_annual") else None)
    var_pct = _fmt(risk.get("var_95", 0) * 100 if risk.get("var_95") is not None else None)

    return f"""# Investment Report: {ticker} ({market})

## Executive Summary
{ticker} ({company}) is trading at ${_fmt(price)} ({currency}).
Overall recommendation: **{final_signal}**

## Fundamental Analysis
- P/E Ratio: {_fmt(fundamental.get('pe_ratio'))}
- Return on Equity: {_fmt(fundamental.get('roe'))}%
- Debt/Equity: {_fmt(fundamental.get('debt_equity'))}
- Revenue Growth: {_fmt(fundamental.get('revenue_growth'))}%
**Signal: {fund_sig} ({_fmt(fundamental.get('confidence'), decimals=1)}% confidence)**

## Technical Analysis
- RSI (14): {_fmt(rsi)} — {rsi_label}
- MACD: {technical.get('macd_signal', 'N/A')}
- Trend: {technical.get('trend', 'N/A')}
- SMA 50 / 200: {_fmt(technical.get('sma_50'))} / {_fmt(technical.get('sma_200'))}
**Signal: {tech_sig}**

## Sentiment Analysis
- Bullish: {_fmt(sentiment.get('bullish_pct'), decimals=1)}% | Bearish: {_fmt(sentiment.get('bearish_pct'), decimals=1)}% | Neutral: {_fmt(sentiment.get('neutral_pct'), decimals=1)}%
- Top headline: "{headline}"
**Signal: {sent_sig}**

## Risk Assessment
- Beta: {_fmt(risk.get('beta'), decimals=4)} | Volatility (annual): {vol_pct}%
- Sharpe Ratio: {_fmt(risk.get('sharpe_ratio'), decimals=4)} | 95% VaR: {var_pct}%
- Risk Level: {risk.get('risk_level', 'N/A')}
{fx_note}

## Final Recommendation
**{final_signal}** — Based on {rationale}
"""


class ReportAgent(BaseAgent):
    """Generates a structured investment report from all agent outputs."""

    def __init__(self) -> None:
        """Load optional fine-tuned Phi model for report generation."""
        super().__init__("ReportAgent")
        self.pipe = load_generator(
            "./models/phi35-finance-report",
            os.getenv("HF_PHI_REPORT", "your-hf-username/phi35-finance-reporter"),
        )
        self.use_model = self.pipe is not None

    def run(self, state: dict) -> dict:
        """
        Produce a markdown investment report and store in state.

        Args:
            state: Pipeline state with all agent outputs.

        Returns:
            State with report string populated.
        """
        data = assemble_report_data(state)

        if self.use_model and self.pipe is not None:
            prompt = build_chatml_prompt(data)
            output = self.pipe(prompt)[0]["generated_text"]
            marker = "<|im_start|>assistant\n"
            if marker in output:
                report = output.split(marker, 1)[1].strip()
                if IM_END in report:
                    report = report.split(IM_END)[0].strip()
            else:
                report = output[len(prompt):].strip()
        else:
            report = build_template_report(state, data)

        state["report"] = report
        return state
