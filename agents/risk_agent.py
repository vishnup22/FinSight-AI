"""Risk metrics agent computing beta, volatility, Sharpe, and VaR."""

from __future__ import annotations

import numpy as np
import pandas as pd

from agents.base_agent import BaseAgent

RISK_FREE_RATE = 0.05
TRADING_DAYS = 252


def _compute_risk_level(volatility: float) -> str:
    """Map annualised volatility to LOW/MEDIUM/HIGH risk level."""
    if volatility > 0.35:
        return "HIGH"
    if volatility > 0.20:
        return "MEDIUM"
    return "LOW"


class RiskAgent(BaseAgent):
    """Computes portfolio risk metrics relative to a market benchmark."""

    def __init__(self) -> None:
        super().__init__("RiskAgent")

    def run(self, state: dict) -> dict:
        """
        Calculate beta, volatility, Sharpe ratio, VaR, and risk level.

        Args:
            state: Pipeline state with price_history and benchmark_history.

        Returns:
            State with risk analysis dict.
        """
        price_history = state.get("price_history")
        benchmark_history = state.get("benchmark_history")
        market = state["ticker_meta"]["market"]

        default = {
            "beta": 1.0,
            "volatility_annual": 0.0,
            "sharpe_ratio": 0.0,
            "var_95": 0.0,
            "fx_risk": market in ("NSE", "BSE"),
            "risk_level": "LOW",
        }

        if (
            price_history is None
            or benchmark_history is None
            or not isinstance(price_history, pd.DataFrame)
            or not isinstance(benchmark_history, pd.DataFrame)
            or len(price_history) == 0
            or len(benchmark_history) == 0
        ):
            state["risk"] = default
            return state

        returns = price_history["Close"].pct_change().dropna()
        bm_returns = benchmark_history["Close"].pct_change().dropna()

        aligned = pd.concat([returns, bm_returns], axis=1, join="inner")
        aligned.columns = ["stock", "benchmark"]

        if len(aligned) < 2:
            state["risk"] = default
            return state

        stock_aligned = aligned["stock"].values
        bm_aligned = aligned["benchmark"].values

        bm_var = np.var(bm_aligned)
        if bm_var == 0:
            beta = 1.0
        else:
            beta = float(np.cov(stock_aligned, bm_aligned)[0][1] / bm_var)

        vol = float(returns.std() * np.sqrt(TRADING_DAYS))
        denom = returns.std() * np.sqrt(TRADING_DAYS)
        if denom == 0:
            sharpe = 0.0
        else:
            sharpe = float((returns.mean() * TRADING_DAYS - RISK_FREE_RATE) / denom)

        var_95 = float(np.percentile(returns, 5))
        fx_risk = market in ("NSE", "BSE")
        risk_level = _compute_risk_level(vol)

        state["risk"] = {
            "beta": round(beta, 4),
            "volatility_annual": round(vol, 4),
            "sharpe_ratio": round(sharpe, 4),
            "var_95": round(var_95, 4),
            "fx_risk": fx_risk,
            "risk_level": risk_level,
        }
        return state
