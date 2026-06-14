---
name: analyse
description: >-
  Runs full FinSight-AI investment analysis on a US or Indian stock via the
  local API. Use when the user asks to analyse, evaluate, research, or get
  buy/sell/hold signals for a ticker (e.g. AAPL, RELIANCE.NS, INFY.NS).
usage: /analyse TICKER [question]
examples:
  - /analyse AAPL
  - /analyse RELIANCE.NS Should I buy?
  - /analyse INFY.NS
---

# Analyse stock

Professional investment analyst powered by FinSight-AI.

## Prerequisites

Confirm API is up: `GET http://localhost:8000/health` → `status: ok`.
If not: `python backend/run.py` (or `make run`).

## Workflow

**Step 1 — Parse input**

- `TICKER`: required (US symbol or `.NS` / `.BO` for India)
- `QUESTION`: optional; default `"Provide a full investment analysis."`
- If ticker missing, ask the user.

**Step 2 — Submit job**

```http
POST http://localhost:8000/api/v1/analyse
Content-Type: application/json

{"ticker": "TICKER", "query": "QUESTION"}
```

Save `job_id` from response.

**Step 3 — Poll status**

```http
GET http://localhost:8000/api/v1/status/{job_id}
```

Every 5 seconds. Tell the user:

- `pending` / `running` → "Collecting data… Running agents… Generating report…"
- `failed` → stop; show `error` field. Say: *Analysis failed. Is the API running? Run `python backend/run.py`.*
- `completed` → continue

**Step 4 — Fetch result**

```http
GET http://localhost:8000/api/v1/result/{job_id}
```

Response is an agent state object. Map fields:

| Template | Source |
|----------|--------|
| Fundamental signal | `fundamental.signal` |
| P/E | `fundamental.pe_ratio` |
| Technical signal | `technical.signal` |
| RSI | `technical.rsi` |
| Sentiment signal | `sentiment.signal` |
| Bullish % | `sentiment.bullish_pct` |
| Risk (level) | `risk.risk_level` |
| Beta | `risk.beta` |
| Overall signal | Majority of `fundamental.signal`, `technical.signal`, `sentiment.signal` |
| Full report | `report` (markdown string) |

## Output template

```markdown
# {TICKER} Analysis

| Agent | Signal | Key Metric |
|-------|--------|------------|
| Fundamental | {fundamental.signal} | P/E: {fundamental.pe_ratio} |
| Technical | {technical.signal} | RSI: {technical.rsi} |
| Sentiment | {sentiment.signal} | {sentiment.bullish_pct}% bullish |
| Risk | {risk.risk_level} | Beta: {risk.beta} |

**Overall: {majority_signal}**

{report}
```

If `errors` array is non-empty, mention warnings briefly after the table.
