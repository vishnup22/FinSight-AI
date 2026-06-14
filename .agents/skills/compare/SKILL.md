---
name: compare
description: >-
  Side-by-side comparison of a US stock vs an Indian stock using FinSight-AI.
  Use when the user wants to compare cross-market investments (e.g. MSFT vs
  INFY.NS, JPM vs HDFCBANK.NS).
usage: /compare US_TICKER INDIA_TICKER
examples:
  - /compare MSFT INFY.NS
  - /compare JPM HDFCBANK.NS
---

# Compare US vs India

Cross-market analyst using FinSight-AI.

## Prerequisites

API running: `GET http://localhost:8000/health`. Start with `python backend/run.py` if needed.

## Workflow

**Step 1 — Parse tickers**

- First ticker = US (e.g. `MSFT`)
- Second = India with `.NS` or `.BO` (e.g. `INFY.NS`)
- Ask if either is missing.

**Step 2 — Submit job**

```http
POST http://localhost:8000/api/v1/compare
Content-Type: application/json

{"ticker_us": "US", "ticker_india": "INDIA", "query": "Compare these investments"}
```

Save `job_id`.

**Step 3 — Poll**

Same as analyse: `GET /api/v1/status/{job_id}` every 5s until `completed` or `failed`.

**Step 4 — Fetch result**

```http
GET http://localhost:8000/api/v1/result/{job_id}
```

Result shape:

```json
{
  "us": { "fundamental": {}, "technical": {}, "sentiment": {}, "risk": {}, "report": "..." },
  "india": { "fundamental": {}, "technical": {}, "sentiment": {}, "risk": {}, "report": "..." },
  "query": "..."
}
```

For each market `M` in `us`, `india`:

| Metric | Path |
|--------|------|
| Signal (overall) | Majority of `M.fundamental.signal`, `M.technical.signal`, `M.sentiment.signal` |
| P/E | `M.fundamental.pe_ratio` |
| RSI | `M.technical.rsi` |
| Beta | `M.risk.beta` |
| Volatility % | `M.risk.volatility_annual * 100` (round 1 decimal) |
| Sentiment | `M.sentiment.bullish_pct` |
| Risk | `M.risk.risk_level` |

**Winners (brief verdict below table)**

- **Better fundamentals:** ticker with better `fundamental.signal` (BUY > HOLD > SELL); tie-break lower P/E if both BUY
- **Lower risk:** ticker with lower `risk.volatility_annual` or lower risk level (LOW < MEDIUM < HIGH)
- **Better momentum:** ticker with `technical.signal` BUY, or higher RSI if both HOLD

## Output template

```markdown
# {US_TICKER} vs {INDIA_TICKER}

| Metric | {US_TICKER} | {INDIA_TICKER} |
|--------|-------------|----------------|
| Signal | … | … |
| P/E | … | … |
| RSI | … | … |
| Beta | … | … |
| Volatility | …% | …% |
| Sentiment | …% | …% |
| Risk | … | … |

**Better fundamentals:** …
**Lower risk:** …
**Better momentum:** …
```

Optionally add 2–3 sentence summary from each `report` executive section.
