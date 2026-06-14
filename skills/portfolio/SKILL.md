---
name: portfolio
description: >-
  Optimises portfolio weights across US and Indian stocks using FinSight-AI
  (equal-weight vs max-Sharpe). Use when the user lists multiple tickers and
  asks for allocation, diversification, or portfolio optimization.
usage: /portfolio TICKER1 TICKER2 [TICKER3 ...]
examples:
  - /portfolio AAPL MSFT INFY.NS
  - /portfolio RELIANCE.NS TCS.NS JPM NVDA
---

# Portfolio optimization

Portfolio manager using FinSight-AI.

## Prerequisites

API running (`GET /health`). Need **2–10 unique tickers**.

## Workflow

**Step 1 — Parse tickers**

Extract all symbols from the message. Minimum 2, maximum 10.

**Step 2 — Submit job**

```http
POST http://localhost:8000/api/v1/portfolio
Content-Type: application/json

{"tickers": ["T1", "T2", "..."], "query": "Optimise allocation"}
```

Save `job_id`.

**Step 3 — Poll**

`GET /api/v1/status/{job_id}` every 5s until `completed` or `failed`.

**Step 4 — Fetch result**

```http
GET http://localhost:8000/api/v1/result/{job_id}
```

If `error` key present (e.g. insufficient overlapping price history), explain it and stop.

Result fields:

| Section | JSON path |
|---------|-----------|
| Equal weights | `equal_weight.weights` — dict `{ticker: weight}` |
| Equal Sharpe | `equal_weight.sharpe_ratio` |
| Equal return % | `equal_weight.annual_return_pct` |
| Equal risk % | `equal_weight.annual_volatility_pct` |
| Optimal weights | `optimal.weights` |
| Optimal Sharpe | `optimal.sharpe_ratio` |
| Optimal return % | `optimal.annual_return_pct` |
| Optimal risk % | `optimal.annual_volatility_pct` |
| Correlation matrix | `correlation_matrix` — nested dict |
| Portfolio VaR 95% | `portfolio_var_95_daily_pct` (daily, already in %) |

**Note:** The API returns portfolio-level expected return and risk, not per-ticker return/risk. Weight column is per ticker; return/risk rows are portfolio totals.

## Output template

```markdown
# Portfolio Analysis

Tickers: {comma-separated list} · Price history rows: {price_rows}

## Equal Weight Allocation

| Ticker | Weight |
|--------|--------|
| … | …% |

Portfolio expected return: {equal_weight.annual_return_pct}% · Risk (vol): {equal_weight.annual_volatility_pct}% · Sharpe: {equal_weight.sharpe_ratio}

## Optimal Allocation (Max Sharpe)

| Ticker | Weight |
|--------|--------|
| … | …% |

Portfolio expected return: {optimal.annual_return_pct}% · Risk (vol): {optimal.annual_volatility_pct}% · Sharpe: {optimal.sharpe_ratio}

## Correlation Matrix

(render correlation_matrix as markdown table)

**Portfolio VaR (95%, 1-day):** {portfolio_var_95_daily_pct}%
```

If `optimal.optimizer_success` is false, note the optimizer fell back and show `optimal.optimizer_message`.
