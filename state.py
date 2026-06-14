from datetime import datetime, timezone
from typing import Any, Optional
from typing_extensions import TypedDict


class TickerMeta(TypedDict):
    raw: str
    symbol: str
    market: str       # "US" | "NSE" | "BSE"
    currency: str     # "USD" | "INR"
    benchmark: str    # "^GSPC" | "^NSEI" | "^BSESN"
    fiscal_year: str  # "JAN-DEC" | "APR-MAR"


class AgentState(TypedDict, total=False):
    job_id: str
    query: str
    ticker_meta: TickerMeta
    price_history: Any           # pd.DataFrame
    benchmark_history: Any       # pd.DataFrame
    info: dict
    financials: dict
    balance_sheet: dict
    cashflow: dict
    headlines: list[str]
    fx_rate_usd_inr: float
    fundamental: dict
    technical: dict
    sentiment: dict
    risk: dict
    rag_context: dict
    memory: dict
    portfolio: dict
    report: str
    report_evaluation: dict
    errors: list[str]
    started_at: str
    completed_at: str
    mlflow_run_id: str
    model_versions: dict


def create_initial_state(ticker: str, query: str, job_id: str = "") -> AgentState:
    ticker = ticker.strip().upper()

    if ticker.endswith(".NS"):
        market, currency, benchmark, fiscal_year = "NSE", "INR", "^NSEI", "APR-MAR"
    elif ticker.endswith(".BO"):
        market, currency, benchmark, fiscal_year = "BSE", "INR", "^BSESN", "APR-MAR"
    else:
        market, currency, benchmark, fiscal_year = "US", "USD", "^GSPC", "JAN-DEC"

    ticker_meta: TickerMeta = {
        "raw": ticker,
        "symbol": ticker,
        "market": market,
        "currency": currency,
        "benchmark": benchmark,
        "fiscal_year": fiscal_year,
    }

    return AgentState(
        job_id=job_id,
        query=query,
        ticker_meta=ticker_meta,
        errors=[],
        started_at=datetime.now(timezone.utc).isoformat(),
    )
