"""Agent that collects market data, financials, news, and FX rates."""

from __future__ import annotations

import os

from dotenv import load_dotenv

from agents.base_agent import BaseAgent
from tools.currency import fetch_usd_inr_rate
from tools.market_data import (
    fetch_benchmark,
    fetch_financials,
    fetch_price_history,
    fetch_ticker_info,
)
from tools.news_fetcher import fetch_india_news, fetch_us_news

load_dotenv()


class DataCollectorAgent(BaseAgent):
    """Fetches price history, fundamentals, benchmark, news, and FX data."""

    def __init__(self) -> None:
        """Initialize the data collector and load NewsAPI key from environment."""
        super().__init__("DataCollectorAgent")
        self.news_api_key = os.getenv("NEWS_API_KEY", "")

    def run(self, state: dict) -> dict:
        """
        Populate state with market data for the requested ticker.

        Args:
            state: Pipeline state with ticker_meta set.

        Returns:
            State enriched with price, financial, benchmark, news, and FX fields.
        """
        ticker_meta = state["ticker_meta"]
        symbol = ticker_meta["symbol"]
        benchmark = ticker_meta["benchmark"]
        market = ticker_meta["market"]

        state["price_history"] = fetch_price_history(symbol)
        state["info"] = fetch_ticker_info(symbol)

        financials = fetch_financials(symbol)
        state["financials"] = financials.get("income")
        state["balance_sheet"] = financials.get("balance")
        state["cashflow"] = financials.get("cashflow")

        state["benchmark_history"] = fetch_benchmark(benchmark)
        state["fx_rate_usd_inr"] = float(fetch_usd_inr_rate())

        if market in ("NSE", "BSE"):
            state["headlines"] = fetch_india_news(symbol)
        else:
            state["headlines"] = fetch_us_news(symbol, self.news_api_key)

        price_rows = len(state["price_history"]) if state["price_history"] is not None else 0
        headline_count = len(state.get("headlines", []))
        self.log(f"Fetched {price_rows} price rows and {headline_count} headlines")
        return state
