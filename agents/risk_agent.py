from __future__ import annotations

import math
from typing import Optional

import numpy as np
import pandas as pd

from agents.base_agent import BaseAgent
from core.memory import memory

_RISK_FREE = 0.05
_TRADING_DAYS = 252


class RiskAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("risk")

    def run(self, state: dict) -> dict:
        ph = state.get("price_history")
        bh = state.get("benchmark_history")
        market = state.get("ticker_meta", {}).get("market", "US")

        if ph is None or not isinstance(ph, pd.DataFrame) or ph.empty:
            state["risk"] = {"error": "no price data", "signal": "HOLD"}
            return state

        stock_returns = ph["Close"].pct_change().dropna()

        # Beta via inner-join aligned returns
        beta: Optional[float] = None
        if bh is not None and isinstance(bh, pd.DataFrame) and not bh.empty:
            bm_returns = bh["Close"].pct_change().dropna()
            aligned = pd.concat(
                [stock_returns.rename("stock"), bm_returns.rename("bm")],
                axis=1,
                join="inner",
            ).dropna()
            if len(aligned) > 10:
                cov = float(aligned["stock"].cov(aligned["bm"]))
                var = float(aligned["bm"].var())
                if var and not math.isnan(var):
                    beta = round(cov / var, 4)

        volatility = round(float(stock_returns.std() * math.sqrt(_TRADING_DAYS)), 4)
        mean_annual = float(stock_returns.mean() * _TRADING_DAYS)
        sharpe: Optional[float] = (
            round((mean_annual - _RISK_FREE) / volatility, 4)
            if volatility != 0 else None
        )
        var_95 = round(float(np.percentile(stock_returns, 5)), 4)
        fx_risk = market in ("NSE", "BSE")

        if volatility > 0.35:
            risk_level = "HIGH"
        elif volatility > 0.20:
            risk_level = "MEDIUM"
        else:
            risk_level = "LOW"
        signal = "SELL" if risk_level == "HIGH" else "HOLD"

        state["risk"] = {
            "beta": beta,
            "volatility_annual": volatility,
            "sharpe_ratio": sharpe,
            "var_95": var_95,
            "fx_risk": fx_risk,
            "risk_level": risk_level,
            "signal": signal,
        }
        self._store_memory(state, signal)
        return state

    def _store_memory(self, state: dict, signal: str) -> None:
        ticker = state.get("ticker_meta", {}).get("symbol", "UNKNOWN")
        metrics = dict(state.get("risk", {}))
        confidence = 80.0 if signal == "SELL" else 60.0
        try:
            result = memory.store_and_recall_sync(ticker, self.name, signal, confidence, metrics)
            state.setdefault("memory", {})[self.name] = result
        except Exception as exc:
            self.log_error("memory store failed", exc)
