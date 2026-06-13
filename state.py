"""Shared state types and helpers for the multi-agent finance system."""

from __future__ import annotations

from typing import Literal, TypedDict

import pandas as pd

Market = Literal["US", "NSE", "BSE"]
Currency = Literal["USD", "INR"]
Benchmark = Literal["^GSPC", "^NSEI", "^BSESN"]
FiscalYear = Literal["JAN-DEC", "APR-MAR"]
Signal = Literal["BUY", "HOLD", "SELL"]
RiskLevel = Literal["LOW", "MEDIUM", "HIGH"]


class TickerMeta(TypedDict):
    """Metadata describing a ticker symbol and its market context."""

    raw: str
    symbol: str
    market: Market
    currency: Currency
    benchmark: Benchmark
    fiscal_year: FiscalYear


class AgentState(TypedDict, total=False):
    """Full mutable state passed between agents during analysis."""

    ticker_meta: TickerMeta
    query: str
    price_history: pd.DataFrame
    benchmark_history: pd.DataFrame
    info: dict
    financials: pd.DataFrame
    balance_sheet: pd.DataFrame
    cashflow: pd.DataFrame
    headlines: list[str]
    fx_rate_usd_inr: float
    fundamental: dict
    technical: dict
    sentiment: dict
    risk: dict
    report: str
    errors: list[str]


def create_initial_state(ticker: str, query: str) -> AgentState:
    """
    Build initial agent state from a raw ticker string and user query.

    Args:
        ticker: Stock symbol (e.g. AAPL, RELIANCE.NS, TCS.BO).
        query: Natural-language question from the user.

    Returns:
        AgentState with ticker_meta populated and an empty errors list.
    """
    raw = ticker.strip().upper()
    symbol = raw

    if raw.endswith(".NS"):
        market: Market = "NSE"
        currency: Currency = "INR"
        benchmark: Benchmark = "^NSEI"
        fiscal_year: FiscalYear = "APR-MAR"
    elif raw.endswith(".BO"):
        market = "BSE"
        currency = "INR"
        benchmark = "^BSESN"
        fiscal_year = "APR-MAR"
    else:
        market = "US"
        currency = "USD"
        benchmark = "^GSPC"
        fiscal_year = "JAN-DEC"

    ticker_meta: TickerMeta = {
        "raw": raw,
        "symbol": symbol,
        "market": market,
        "currency": currency,
        "benchmark": benchmark,
        "fiscal_year": fiscal_year,
    }

    return AgentState(ticker_meta=ticker_meta, query=query, errors=[])


def to_usd(value: float, state: AgentState) -> float:
    """
    Convert a monetary value to USD using the state's FX rate when needed.

    Args:
        value: Amount in the ticker's native currency.
        state: Current agent state containing ticker_meta and fx_rate_usd_inr.

    Returns:
        Value expressed in USD.
    """
    currency = state["ticker_meta"]["currency"]
    if currency == "INR":
        rate = state.get("fx_rate_usd_inr", 83.5)
        if rate == 0:
            return value
        return value / rate
    return value
