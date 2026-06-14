from __future__ import annotations

import logging
from zoneinfo import ZoneInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from orchestrator import Orchestrator

WATCHLIST = ["AAPL", "MSFT", "NVDA", "RELIANCE.NS", "INFY.NS", "TCS.NS"]


class AnalysisScheduler:
    def __init__(self, watchlist: list[str] | None = None) -> None:
        self.watchlist = watchlist or WATCHLIST
        self.scheduler = AsyncIOScheduler()
        self.logger = logging.getLogger("scheduler.analysis")
        self.orchestrator = Orchestrator()
        self._configured = False

    def start(self) -> None:
        if not self._configured:
            self.scheduler.add_job(
                self._run_watchlist,
                "cron",
                hour=9,
                minute=30,
                timezone=ZoneInfo("America/New_York"),
                id="us_market_open",
                replace_existing=True,
            )
            self.scheduler.add_job(
                self._run_watchlist,
                "cron",
                hour=9,
                minute=15,
                timezone=ZoneInfo("Asia/Kolkata"),
                id="india_market_open",
                replace_existing=True,
            )
            self._configured = True
        if not self.scheduler.running:
            self.scheduler.start()

    def stop(self) -> None:
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)

    async def _run_watchlist(self) -> None:
        digest = []
        for ticker in self.watchlist:
            try:
                state = self.orchestrator.run(
                    ticker, f"Daily scheduled analysis for {ticker}"
                )
                digest.append(
                    {
                        "ticker": ticker,
                        "fundamental": state.get("fundamental", {}).get("signal"),
                        "technical": state.get("technical", {}).get("signal"),
                        "sentiment": state.get("sentiment", {}).get("signal"),
                        "risk": state.get("risk", {}).get("risk_level"),
                    }
                )
            except Exception as exc:
                digest.append({"ticker": ticker, "error": str(exc)})
        self.logger.info("Daily FinSight-AI digest: %s", digest)


scheduler = AnalysisScheduler()
