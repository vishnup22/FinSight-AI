from __future__ import annotations

import feedparser
import requests
import yfinance as yf

from agents.base_agent import BaseAgent

_INDIA_FEEDS = {
    "economic_times": "https://economictimes.indiatimes.com/markets/rss.cms",
    "moneycontrol": "https://www.moneycontrol.com/rss/MCtopnews.xml",
    "hindu_business": "https://www.thehindubusinessline.com/markets/?service=rss",
}


class DataCollectorAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("data_collector")

    def run(self, state: dict) -> dict:
        meta = state["ticker_meta"]
        symbol = meta["symbol"]
        benchmark = meta["benchmark"]
        market = meta["market"]
        ticker = yf.Ticker(symbol)
        try:
            ph = ticker.history(period="1y")
            state["price_history"] = ph
            self.log(f"price_history: {len(ph)} rows for {symbol}")
        except Exception as exc:
            self.log_error("price_history failed", exc)
            state.setdefault("errors", []).append(f"price_history: {exc}")
        try:
            state["info"] = ticker.info
        except Exception as exc:
            self.log_error("info failed", exc)
            state["info"] = {}
        try:
            df = ticker.financials
            state["financials"] = (
                df.to_dict() if df is not None and (not df.empty) else {}
            )
        except Exception as exc:
            self.log_error("financials failed", exc)
            state["financials"] = {}
        try:
            df = ticker.balance_sheet
            state["balance_sheet"] = (
                df.to_dict() if df is not None and (not df.empty) else {}
            )
        except Exception as exc:
            self.log_error("balance_sheet failed", exc)
            state["balance_sheet"] = {}
        try:
            df = ticker.cashflow
            state["cashflow"] = (
                df.to_dict() if df is not None and (not df.empty) else {}
            )
        except Exception as exc:
            self.log_error("cashflow failed", exc)
            state["cashflow"] = {}
        try:
            bm = yf.Ticker(benchmark)
            state["benchmark_history"] = bm.history(period="1y")
        except Exception as exc:
            self.log_error("benchmark_history failed", exc)
            state["benchmark_history"] = None
        try:
            fx = yf.Ticker("USDINR=X")
            hist = fx.history(period="5d")
            state["fx_rate_usd_inr"] = (
                float(hist["Close"].iloc[-1]) if not hist.empty else 83.5
            )
        except Exception as exc:
            self.log_error("fx_rate failed", exc)
            state["fx_rate_usd_inr"] = 83.5
        if market == "US":
            state["headlines"] = self._fetch_us_news(symbol)
        else:
            state["headlines"] = self._fetch_india_news(symbol)
        return state

    def _fetch_us_news(self, symbol: str) -> list[str]:
        from core.config import get_settings

        api_key = get_settings().news_api_key
        if not api_key:
            return []
        try:
            resp = requests.get(
                "https://newsapi.org/v2/everything",
                params={
                    "q": symbol,
                    "pageSize": 30,
                    "language": "en",
                    "sortBy": "publishedAt",
                },
                headers={"X-Api-Key": api_key},
                timeout=10,
            )
            resp.raise_for_status()
            return [
                a["title"] for a in resp.json().get("articles", []) if a.get("title")
            ]
        except Exception as exc:
            self.log_error("US news fetch failed", exc)
            return []

    def _fetch_india_news(self, symbol: str) -> list[str]:
        base = symbol.split(".")[0].lower()
        headlines: list[str] = []
        for feed_name, url in _INDIA_FEEDS.items():
            try:
                feed = feedparser.parse(url)
                for entry in feed.entries:
                    title = entry.get("title", "")
                    if base in title.lower():
                        headlines.append(title)
            except Exception as exc:
                self.log_error(f"RSS {feed_name} failed", exc)
        return headlines[:30]
