from __future__ import annotations

import asyncio
from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo

import pandas_ta as ta
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from tools.market_data import fetch_price_history

router = APIRouter(tags=["stream"])


@router.websocket("/ws/stream/{ticker}")
async def stream_ticker(websocket: WebSocket, ticker: str) -> None:
    await websocket.accept()
    ticker = ticker.strip().upper()
    try:
        while True:
            history = fetch_price_history(ticker, period="3mo")
            payload = _stream_payload(ticker, history)
            await websocket.send_json(payload)
            await asyncio.sleep(5)
    except WebSocketDisconnect:
        return


def _stream_payload(ticker: str, history) -> dict:
    now = datetime.now(timezone.utc)
    if history is None or history.empty:
        return {
            "ticker": ticker,
            "price": None,
            "change_pct": None,
            "rsi": None,
            "macd_signal": None,
            "timestamp": now.isoformat(),
            "market_open": _market_open(ticker),
        }
    close = history["Close"].dropna()
    price = float(close.iloc[-1])
    previous = float(close.iloc[-2]) if len(close) > 1 else price
    rsi_series = ta.rsi(close, length=14)
    macd_df = ta.macd(close, fast=12, slow=26, signal=9)
    rsi = (
        float(rsi_series.dropna().iloc[-1])
        if rsi_series is not None and (not rsi_series.dropna().empty)
        else None
    )
    macd_signal = None
    if macd_df is not None and (not macd_df.dropna().empty):
        macd_signal = float(macd_df.dropna().iloc[-1, 2])
    return {
        "ticker": ticker,
        "price": round(price, 4),
        "change_pct": round((price / previous - 1.0) * 100, 4) if previous else 0.0,
        "rsi": round(rsi, 4) if rsi is not None else None,
        "macd_signal": round(macd_signal, 4) if macd_signal is not None else None,
        "timestamp": now.isoformat(),
        "market_open": _market_open(ticker),
    }


def _market_open(ticker: str) -> bool:
    if ticker.endswith((".NS", ".BO")):
        local = datetime.now(ZoneInfo("Asia/Kolkata"))
        return local.weekday() < 5 and time(9, 15) <= local.time() <= time(15, 30)
    local = datetime.now(ZoneInfo("America/New_York"))
    return local.weekday() < 5 and time(9, 30) <= local.time() <= time(16, 0)
