from __future__ import annotations

import numpy as np
import pandas as pd

from agents.base_agent import BaseAgent
from agents.risk_agent import RiskAgent
from agents.sentiment_agent import SentimentAgent
from agents.technical_agent import TechnicalAgent
from state import create_initial_state


def test_ticker_us():
    state = create_initial_state("AAPL", "test")
    meta = state["ticker_meta"]
    assert meta["market"] == "US"
    assert meta["currency"] == "USD"
    assert meta["benchmark"] == "^GSPC"


def test_ticker_nse():
    state = create_initial_state("RELIANCE.NS", "test")
    meta = state["ticker_meta"]
    assert meta["market"] == "NSE"
    assert meta["currency"] == "INR"
    assert meta["benchmark"] == "^NSEI"


def test_ticker_bse():
    state = create_initial_state("RELIANCE.BO", "test")
    assert state["ticker_meta"]["market"] == "BSE"


def test_technical_synthetic():
    close = pd.Series(np.linspace(100, 140, 200))
    df = pd.DataFrame(
        {
            "Open": close,
            "High": close + 1,
            "Low": close - 1,
            "Close": close,
            "Volume": np.full(200, 1000000),
        }
    )
    state = {"price_history": df, "ticker_meta": {"symbol": "TEST"}}
    result = TechnicalAgent().run(state)
    technical = result["technical"]
    for key in (
        "rsi",
        "rsi_label",
        "macd_line",
        "macd_signal_line",
        "macd_label",
        "trend",
        "sma_50",
        "sma_200",
        "bollinger_upper",
        "bollinger_lower",
        "signal",
    ):
        assert key in technical


def test_risk_metrics():
    close = pd.Series(
        100 * np.cumprod(1 + np.random.default_rng(42).normal(0.001, 0.01, 220))
    )
    benchmark = pd.Series(
        100 * np.cumprod(1 + np.random.default_rng(43).normal(0.0008, 0.008, 220))
    )
    state = {
        "ticker_meta": {"market": "US", "symbol": "TEST"},
        "price_history": pd.DataFrame({"Close": close}),
        "benchmark_history": pd.DataFrame({"Close": benchmark}),
    }
    result = RiskAgent().run(state)
    risk = result["risk"]
    for key in ("beta", "volatility_annual", "sharpe_ratio", "var_95"):
        assert isinstance(risk[key], float)


def test_sentiment_empty():
    state = {"ticker_meta": {"symbol": "TEST"}, "headlines": []}
    result = SentimentAgent().run(state)
    assert result["sentiment"]["bullish_pct"] == 0.0
    assert result["sentiment"]["signal"] == "HOLD"


def test_base_safe_run():
    class RaisingAgent(BaseAgent):
        def __init__(self):
            super().__init__("raising")

        def run(self, state: dict) -> dict:
            raise RuntimeError("boom")

    state = RaisingAgent().safe_run({"errors": []})
    assert any(("raising: boom" in error for error in state["errors"]))
