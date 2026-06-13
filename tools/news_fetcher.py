"""News retrieval for US (NewsAPI) and Indian (RSS) markets."""

from __future__ import annotations

import feedparser
import requests

INDIA_FEEDS = {
    "economic_times": "https://economictimes.indiatimes.com/markets/rss.cms",
    "moneycontrol": "https://www.moneycontrol.com/rss/marketreports.xml",
    "hindu_business": "https://www.thehindubusinessline.com/markets/?service=rss",
}


def fetch_us_news(symbol: str, api_key: str, page_size: int = 30) -> list[str]:
    """
    Fetch US market headlines for a symbol via NewsAPI.

    Args:
        symbol: Stock ticker (e.g. AAPL).
        api_key: NewsAPI.org API key.
        page_size: Maximum number of articles to return.

    Returns:
        List of headline strings, or empty list on failure.
    """
    try:
        url = "https://newsapi.org/v2/everything"
        params = {
            "q": symbol,
            "language": "en",
            "sortBy": "publishedAt",
            "pageSize": page_size,
            "apiKey": api_key,
        }
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
        articles = data.get("articles", [])
        headlines = [
            article["title"]
            for article in articles
            if article.get("title")
        ]
        return headlines[:page_size]
    except Exception as exc:
        print(f"[news_fetcher] Warning: fetch_us_news failed for {symbol}: {exc}")
        return []


def fetch_india_news(symbol: str) -> list[str]:
    """
    Fetch Indian market headlines matching a symbol from RSS feeds.

    Args:
        symbol: NSE/BSE symbol (e.g. RELIANCE.NS).

    Returns:
        Up to 30 matching headline strings, or empty list on failure.
    """
    try:
        base_symbol = symbol.split(".")[0].lower()
        headlines: list[str] = []
        for feed_url in INDIA_FEEDS.values():
            feed = feedparser.parse(feed_url)
            for entry in feed.entries:
                title = entry.get("title", "")
                if base_symbol in title.lower():
                    headlines.append(title)
                    if len(headlines) >= 30:
                        return headlines
        return headlines
    except Exception as exc:
        print(f"[news_fetcher] Warning: fetch_india_news failed for {symbol}: {exc}")
        return []
