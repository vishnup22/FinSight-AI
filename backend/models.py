from __future__ import annotations

import re

from pydantic import BaseModel, Field, field_validator

_TICKER_RE = re.compile("^[A-Z0-9.]+$")


def _normalise_ticker(value: str) -> str:
    value = value.strip().upper()
    if not _TICKER_RE.fullmatch(value):
        raise ValueError(
            "ticker must contain only uppercase letters, numbers, and dots"
        )
    return value


class AnalyseRequest(BaseModel):
    ticker: str
    query: str = "Provide a full investment analysis."

    @field_validator("ticker")
    @classmethod
    def validate_ticker(cls, value: str) -> str:
        return _normalise_ticker(value)


class CompareRequest(BaseModel):
    ticker_us: str
    ticker_india: str
    query: str = "Compare these two investments."

    @field_validator("ticker_us", "ticker_india")
    @classmethod
    def validate_tickers(cls, value: str) -> str:
        return _normalise_ticker(value)


class PortfolioRequest(BaseModel):
    tickers: list[str] = Field(min_length=2, max_length=10)
    query: str = "Analyze this portfolio."

    @field_validator("tickers")
    @classmethod
    def validate_ticker_list(cls, value: list[str]) -> list[str]:
        tickers = [_normalise_ticker(ticker) for ticker in value]
        if len(set(tickers)) != len(tickers):
            raise ValueError("tickers must be unique")
        return tickers


class BacktestRequest(BaseModel):
    ticker: str
    start: str
    end: str
    initial_capital: float = Field(default=10000.0, gt=0)

    @field_validator("ticker")
    @classmethod
    def validate_ticker(cls, value: str) -> str:
        return _normalise_ticker(value)


class JobResponse(BaseModel):
    job_id: str
    status: str
    message: str
