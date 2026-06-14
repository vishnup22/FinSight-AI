from __future__ import annotations

import json
import math
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from agents.data_collector import DataCollectorAgent
from agents.fundamental_agent import FundamentalAgent
from agents.rag_agent import RAGAgent
from agents.report_agent import ReportAgent
from agents.risk_agent import RiskAgent
from agents.sentiment_agent import SentimentAgent
from agents.technical_agent import TechnicalAgent
from core.logger import get_logger
from state import create_initial_state
from tools.market_data import fetch_price_history


class Orchestrator:
    def __init__(self) -> None:
        self.data_agent = DataCollectorAgent()
        self.fundamental_agent = FundamentalAgent()
        self.technical_agent = TechnicalAgent()
        self.sentiment_agent = SentimentAgent()
        self.risk_agent = RiskAgent()
        self.rag_agent = RAGAgent()
        self.report_agent = ReportAgent()
        self.executor = ThreadPoolExecutor(max_workers=4)
        self.logger = get_logger("orchestrator")

    def run(self, ticker: str, query: str, job_id: str = "") -> dict:
        started = time.monotonic()
        state = create_initial_state(ticker, query, job_id)
        symbol = state.get("ticker_meta", {}).get("symbol", ticker)
        self.logger.info("Analysis started", extra={"ticker": symbol, "job_id": job_id})
        state = self.data_agent.safe_run(state)
        price_history = state.get("price_history")
        if (
            price_history is None
            or getattr(price_history, "empty", False)
            or len(price_history) == 0
        ):
            message = "Data collection failed: no price history"
            state.setdefault("errors", []).append(message)
            state["report"] = f"# Investment Report: {symbol}\n\n{message}."
            state["completed_at"] = datetime.now(timezone.utc).isoformat()
            self.logger.error(
                "Analysis failed", extra={"ticker": symbol, "error": message}
            )
            return state
        parallel_agents = [
            self.fundamental_agent,
            self.technical_agent,
            self.sentiment_agent,
            self.risk_agent,
            self.rag_agent,
        ]
        futures = {
            self.executor.submit(agent.safe_run, self._parallel_state(state)): agent
            for agent in parallel_agents
        }
        for future in as_completed(futures):
            result = future.result()
            for key in ("fundamental", "technical", "sentiment", "risk", "rag_context"):
                if key in result:
                    state[key] = result[key]
            state.setdefault("errors", []).extend(result.get("errors", []))
        state = self.report_agent.safe_run(state)
        self._log_model_run(state, ticker=symbol, job_id=job_id)
        state["completed_at"] = datetime.now(timezone.utc).isoformat()
        duration_ms = int((time.monotonic() - started) * 1000)
        self.logger.info(
            "Analysis completed",
            extra={
                "ticker": symbol,
                "job_id": job_id,
                "duration_ms": duration_ms,
                "error_count": len(state.get("errors", [])),
            },
        )
        return state

    def run_comparison(self, ticker_us: str, ticker_india: str, query: str) -> dict:
        futures = {
            self.executor.submit(self.run, ticker_us, query): "us",
            self.executor.submit(self.run, ticker_india, query): "india",
        }
        result: dict[str, Any] = {"query": query}
        for future in as_completed(futures):
            result[futures[future]] = future.result()
        return {"us": result.get("us"), "india": result.get("india"), "query": query}

    def run_portfolio(self, tickers: list[str], query: str) -> dict:
        histories = {
            ticker: fetch_price_history(ticker, period="1y") for ticker in tickers
        }
        closes = pd.DataFrame(
            {
                ticker: history["Close"]
                for ticker, history in histories.items()
                if history is not None and (not history.empty) and ("Close" in history)
            }
        ).dropna()
        if closes.empty or len(closes.columns) < 2:
            return {
                "query": query,
                "tickers": tickers,
                "error": "At least two tickers with overlapping price history are required",
            }
        returns = closes.pct_change().dropna()
        mean_returns = returns.mean() * 252
        covariance = returns.cov() * 252
        valid_tickers = list(closes.columns)
        n_assets = len(valid_tickers)
        equal_weights = np.repeat(1.0 / n_assets, n_assets)
        equal_metrics = self._portfolio_metrics(
            equal_weights, mean_returns, covariance, returns
        )
        constraints = {
            "type": "eq",
            "fun": lambda weights: float(np.sum(weights) - 1.0),
        }
        bounds = tuple(((0.0, 1.0) for _ in range(n_assets)))
        optimized = minimize(
            lambda weights: (
                -self._portfolio_metrics(weights, mean_returns, covariance, returns)[
                    "sharpe_ratio"
                ]
            ),
            equal_weights,
            method="SLSQP",
            bounds=bounds,
            constraints=constraints,
            options={"maxiter": 500, "ftol": 1e-09},
        )
        optimal_weights = optimized.x if optimized.success else equal_weights
        optimal_metrics = self._portfolio_metrics(
            optimal_weights, mean_returns, covariance, returns
        )
        portfolio = {
            "query": query,
            "tickers": valid_tickers,
            "price_rows": len(closes),
            "correlation_matrix": closes.pct_change()
            .dropna()
            .corr()
            .round(4)
            .to_dict(),
            "equal_weight": {
                "weights": dict(
                    zip(valid_tickers, np.round(equal_weights, 6).tolist())
                ),
                **equal_metrics,
            },
            "optimal": {
                "weights": dict(
                    zip(valid_tickers, np.round(optimal_weights, 6).tolist())
                ),
                "optimizer_success": bool(optimized.success),
                "optimizer_message": str(optimized.message),
                **optimal_metrics,
            },
            "portfolio_var_95_daily_pct": optimal_metrics["var_95_daily_pct"],
        }
        return portfolio

    def serialise(self, state: dict) -> dict:
        return json.loads(
            json.dumps(
                state,
                default=lambda x: (
                    float(x)
                    if hasattr(x, "item")
                    else (
                        x.isoformat()
                        if hasattr(x, "isoformat")
                        else (
                            x.to_dict(orient="records")
                            if hasattr(x, "to_dict")
                            else str(x)
                        )
                    )
                ),
            )
        )

    def _log_model_run(self, state: dict, ticker: str, job_id: str) -> None:
        try:
            from core.model_registry import registry

            model_versions = registry.get_model_versions()
            run_id = registry.log_run(
                job_id,
                ticker,
                model_versions,
                {
                    "fundamental_confidence": state.get("fundamental", {}).get(
                        "confidence"
                    ),
                    "bullish_pct": state.get("sentiment", {}).get("bullish_pct"),
                    "beta": state.get("risk", {}).get("beta"),
                    "report_score": state.get("report_evaluation", {}).get("overall"),
                },
            )
            state["mlflow_run_id"] = run_id
            state["model_versions"] = model_versions
        except Exception as exc:
            state.setdefault("errors", []).append(f"mlflow registry: {exc}")

    def _portfolio_metrics(
        self,
        weights: np.ndarray,
        mean_returns: pd.Series,
        covariance: pd.DataFrame,
        returns: pd.DataFrame,
    ) -> dict:
        annual_return = float(np.dot(weights, mean_returns))
        annual_volatility = float(
            math.sqrt(np.dot(weights.T, np.dot(covariance, weights)))
        )
        sharpe_ratio = (
            (annual_return - 0.05) / annual_volatility if annual_volatility else 0.0
        )
        daily_returns = returns.dot(weights)
        var_95 = float(np.percentile(daily_returns, 5) * 100)
        return {
            "annual_return_pct": round(annual_return * 100, 2),
            "annual_volatility_pct": round(annual_volatility * 100, 2),
            "sharpe_ratio": round(float(sharpe_ratio), 4),
            "var_95_daily_pct": round(var_95, 2),
        }

    def _parallel_state(self, state: dict) -> dict:
        worker_state = dict(state)
        worker_state["errors"] = []
        return worker_state


orchestrator = Orchestrator()
