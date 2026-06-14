from __future__ import annotations

import math
from datetime import datetime

import numpy as np
import pandas as pd
import yfinance as yf

from agents.fundamental_agent import FundamentalAgent


class Backtester:
    def run(
        self, ticker: str, start: str, end: str, initial_capital: float = 10000.0
    ) -> dict:
        prices = yf.Ticker(ticker).history(start=start, end=end, interval="1d")
        if prices is None or prices.empty:
            raise RuntimeError(
                f"No price history for {ticker} between {start} and {end}"
            )
        monthly = prices.resample("ME").last().dropna(subset=["Close"])
        if monthly.empty:
            raise RuntimeError("No monthly price points available")
        agent = FundamentalAgent()
        ticker_info = yf.Ticker(ticker).info or {}
        cash = float(initial_capital)
        shares = 0.0
        trades = 0
        wins = 0
        last_buy_price: float | None = None
        values: list[dict] = []
        for dt, row in monthly.iterrows():
            month_prices = prices.loc[:dt]
            state = {
                "ticker_meta": {"symbol": ticker},
                "price_history": month_prices,
                "info": ticker_info,
            }
            state = agent.run(state)
            signal = state.get("fundamental", {}).get("signal", "HOLD")
            close = float(row["Close"])
            if signal == "BUY" and cash > 0:
                shares = cash / close
                cash = 0.0
                trades += 1
                last_buy_price = close
            elif signal == "SELL" and shares > 0:
                cash = shares * close
                shares = 0.0
                trades += 1
                if last_buy_price is not None and close > last_buy_price:
                    wins += 1
                last_buy_price = None
            value = cash + shares * close
            values.append(
                {
                    "date": dt.date().isoformat(),
                    "close": close,
                    "signal": signal,
                    "portfolio_value": round(value, 2),
                }
            )
        final_value = values[-1]["portfolio_value"]
        start_price = float(monthly["Close"].iloc[0])
        end_price = float(monthly["Close"].iloc[-1])
        total_return = (final_value / initial_capital - 1.0) * 100
        benchmark_return = (end_price / start_price - 1.0) * 100
        series = pd.Series([v["portfolio_value"] for v in values], dtype=float)
        returns = series.pct_change().dropna()
        drawdown = (series / series.cummax() - 1.0).min() * 100
        sharpe = 0.0
        if not returns.empty and float(returns.std()) != 0.0:
            sharpe = float(returns.mean() / returns.std() * math.sqrt(12))
        return {
            "ticker": ticker,
            "start": datetime.fromisoformat(start).date().isoformat(),
            "end": datetime.fromisoformat(end).date().isoformat(),
            "initial_capital": initial_capital,
            "final_value": round(float(final_value), 2),
            "total_return_pct": round(float(total_return), 2),
            "benchmark_return_pct": round(float(benchmark_return), 2),
            "alpha_pct": round(float(total_return - benchmark_return), 2),
            "max_drawdown_pct": round(float(drawdown), 2),
            "win_rate_pct": round(wins / trades * 100 if trades else 0.0, 2),
            "total_trades": trades,
            "sharpe_ratio": round(sharpe, 4),
            "monthly_values": values,
        }
