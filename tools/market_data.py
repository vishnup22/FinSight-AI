from __future__ import annotations

import pandas as pd
import yfinance as yf


def fetch_price_history(ticker: str, period: str = "1y") -> pd.DataFrame:
    try:
        data = yf.Ticker(ticker).history(period=period)
        if data is None or data.empty:
            print(f"[market_data] Warning: no price history for {ticker}")
            return pd.DataFrame()
        return data
    except Exception as exc:
        print(f"[market_data] Warning: fetch_price_history failed for {ticker}: {exc}")
        return pd.DataFrame()


def fetch_ticker_info(ticker: str) -> dict:
    try:
        info = yf.Ticker(ticker).info
        if info is None:
            return {}
        return dict(info)
    except Exception as exc:
        print(f"[market_data] Warning: fetch_ticker_info failed for {ticker}: {exc}")
        return {}


def fetch_financials(ticker: str) -> dict:
    empty: dict[str, pd.DataFrame] = {
        "income": pd.DataFrame(),
        "balance": pd.DataFrame(),
        "cashflow": pd.DataFrame(),
    }
    try:
        stock = yf.Ticker(ticker)
        income = stock.financials
        balance = stock.balance_sheet
        cashflow = stock.cashflow
        return {
            "income": income if income is not None else pd.DataFrame(),
            "balance": balance if balance is not None else pd.DataFrame(),
            "cashflow": cashflow if cashflow is not None else pd.DataFrame(),
        }
    except Exception as exc:
        print(f"[market_data] Warning: fetch_financials failed for {ticker}: {exc}")
        return empty


def fetch_benchmark(benchmark_ticker: str, period: str = "1y") -> pd.DataFrame:
    return fetch_price_history(benchmark_ticker, period=period)
