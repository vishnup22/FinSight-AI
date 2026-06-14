---
name: digest
description: >-
  Runs FinSight-AI analysis on the full watchlist and summarizes buy/sell/hold
  signals. Use when the user asks for a daily digest, watchlist summary, or
  market overview across all tracked tickers.
usage: /digest
---

# Daily digest

Portfolio monitor using FinSight-AI.

## Prerequisites

API running. Watchlist: `GET http://localhost:8000/api/v1/watchlist` → `{"tickers": [...]}` (default: AAPL, MSFT, NVDA, RELIANCE.NS, INFY.NS, TCS.NS).

## Workflow

**Step 1 — Load watchlist**

```http
GET http://localhost:8000/api/v1/watchlist
```

**Step 2 — Submit analyse job for each ticker**

For each ticker in `tickers`:

```http
POST http://localhost:8000/api/v1/analyse
Content-Type: application/json

{"ticker": "T", "query": "Daily digest summary"}
```

Collect all `job_id`s. Tell user: "Running analysis on {n} tickers…"

**Step 3 — Poll all jobs**

Poll each `GET /api/v1/status/{job_id}` every 5s until every job is `completed` or `failed`. Show progress (e.g. "4/6 complete").

**Step 4 — Fetch results**

For each completed job: `GET /api/v1/result/{job_id}`.

Per ticker, extract:

| Column | Source |
|--------|--------|
| Signal | Majority of `fundamental.signal`, `technical.signal`, `sentiment.signal` |
| RSI | `technical.rsi` |
| Sentiment | `sentiment.bullish_pct` + "%" |
| Risk | `risk.risk_level` |

Group tickers by overall signal for the summary lines.

Skip failed tickers in the table; list them under a **Failed** note.

## Output template

```markdown
# FinSight-AI Daily Digest

| Ticker | Signal | RSI | Sentiment | Risk |
|--------|--------|-----|-----------|------|
| … | … | … | …% | … |

**Buy signals today:** {count} — {tickers}
**Sell signals today:** {count} — {tickers}
**Hold signals today:** {count} — {tickers}
```

If watchlist has many tickers, warn that full digest can take several minutes on CPU.
