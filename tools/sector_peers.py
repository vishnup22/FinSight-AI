from __future__ import annotations

import yfinance as yf

SECTOR_PEERS = {
    "Technology": ["AAPL", "MSFT", "NVDA", "GOOGL", "META"],
    "Finance": ["JPM", "BAC", "WFC", "GS", "MS"],
    "Energy": ["XOM", "CVX", "COP", "SLB", "EOG"],
    "Healthcare": ["UNH", "JNJ", "PFE", "MRK", "ABBV"],
    "Consumer": ["AMZN", "WMT", "COST", "PG", "KO"],
    "IT": ["INFY.NS", "TCS.NS", "WIPRO.NS", "HCLTECH.NS", "TECHM.NS"],
    "Banking": [
        "HDFCBANK.NS",
        "ICICIBANK.NS",
        "SBIN.NS",
        "KOTAKBANK.NS",
        "AXISBANK.NS",
    ],
    "Auto": ["TATAMOTORS.NS", "M&M.NS", "MARUTI.NS", "BAJAJ-AUTO.NS", "EICHERMOT.NS"],
}


def get_sector(ticker: str) -> str:
    try:
        info = yf.Ticker(ticker).info or {}
        sector = info.get("sector")
        if sector == "Financial Services":
            return "Finance" if not ticker.endswith((".NS", ".BO")) else "Banking"
        if sector == "Technology":
            return "Technology"
        if sector == "Energy":
            return "Energy"
        if sector == "Healthcare":
            return "Healthcare"
        if sector in ("Consumer Cyclical", "Consumer Defensive"):
            return "Consumer"
    except Exception:
        pass
    upper = ticker.upper()
    for sector, peers in SECTOR_PEERS.items():
        if upper in peers:
            return sector
    if upper.endswith((".NS", ".BO")):
        return "IT"
    return "Technology"


def get_peers(ticker: str, limit: int = 3) -> list[str]:
    sector = get_sector(ticker)
    peers = [
        peer for peer in SECTOR_PEERS.get(sector, []) if peer.upper() != ticker.upper()
    ]
    return peers[:limit]
