"""Pipeline orchestrator coordinating all analysis agents."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed

from agents.data_collector import DataCollectorAgent
from agents.fundamental_agent import FundamentalAgent
from agents.report_agent import ReportAgent
from agents.risk_agent import RiskAgent
from agents.sentiment_agent import SentimentAgent
from agents.technical_agent import TechnicalAgent
from state import AgentState, create_initial_state


class Orchestrator:
    """Runs the multi-agent financial analysis pipeline."""

    def __init__(self) -> None:
        """Instantiate all six analysis agents."""
        self.data_agent = DataCollectorAgent()
        self.fundamental_agent = FundamentalAgent()
        self.technical_agent = TechnicalAgent()
        self.sentiment_agent = SentimentAgent()
        self.risk_agent = RiskAgent()
        self.report_agent = ReportAgent()

    def run(self, ticker: str, query: str) -> AgentState:
        """
        Execute the full analysis pipeline for a single ticker.

        Args:
            ticker: Stock symbol.
            query: User question or analysis context.

        Returns:
            Completed AgentState with all agent outputs.

        Raises:
            RuntimeError: If data collection returns no price history.
        """
        state = create_initial_state(ticker, query)
        state = self.data_agent.safe_run(state)

        price_history = state.get("price_history")
        if price_history is None or len(price_history) == 0:
            raise RuntimeError("Data collection failed")

        parallel_agents = [
            self.fundamental_agent,
            self.technical_agent,
            self.sentiment_agent,
            self.risk_agent,
        ]

        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {
                executor.submit(agent.safe_run, dict(state)): agent
                for agent in parallel_agents
            }
            for future in as_completed(futures):
                result = future.result()
                for key in ("fundamental", "technical", "sentiment", "risk"):
                    if key in result:
                        state[key] = result[key]
                if "errors" in result:
                    state.setdefault("errors", []).extend(result["errors"])

        state = self.report_agent.safe_run(state)
        return state

    def run_comparison(self, ticker_us: str, ticker_india: str, query: str) -> dict:
        """
        Run independent analyses for a US and Indian ticker.

        Args:
            ticker_us: US market ticker (e.g. AAPL).
            ticker_india: Indian market ticker (e.g. RELIANCE.NS).
            query: User question.

        Returns:
            Dict with us, india, and query keys.
        """
        state_us = self.run(ticker_us, query)
        state_india = self.run(ticker_india, query)
        return {"us": state_us, "india": state_india, "query": query}
