# FinSight-AI API Reference (for skills)

Base URL: `http://localhost:8000`

## Start the server

```bash
python backend/run.py
# or: make run
```

Health check: `GET /health` → `{"status":"ok", ...}`

## Async jobs (analyse, compare, portfolio)

1. `POST` endpoint → `{"job_id","status":"pending","message"}`
2. Poll `GET /api/v1/status/{job_id}` every 5s until `status` is `completed` or `failed`
3. If `failed`, show `error` from status response
4. If `completed`, `GET /api/v1/result/{job_id}`

Status values: `pending` → `running` → `completed` | `failed`

## Agent result fields (single-stock state)

| Display | JSON path |
|---------|-----------|
| Fundamental signal | `fundamental.signal` |
| P/E | `fundamental.pe_ratio` |
| Technical signal | `technical.signal` |
| RSI | `technical.rsi` |
| Sentiment signal | `sentiment.signal` |
| Bullish % | `sentiment.bullish_pct` |
| Risk level | `risk.risk_level` |
| Risk signal | `risk.signal` |
| Beta | `risk.beta` |
| Volatility (annual, decimal) | `risk.volatility_annual` — multiply by 100 for % |
| Report markdown | `report` |

## Majority overall signal

Count votes from `fundamental.signal`, `technical.signal`, `sentiment.signal` (each BUY/HOLD/SELL). Plurality wins; ties → HOLD.

## Ticker formats

- US: `AAPL`, `MSFT` (no suffix)
- NSE: `RELIANCE.NS`, `INFY.NS`
- BSE: `RELIANCE.BO`
