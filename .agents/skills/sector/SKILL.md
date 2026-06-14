---
name: sector
description: >-
  Compares a stock against up to 3 sector peers using FinSight-AI. Use when
  the user asks about sector comparison, peer analysis, or how a stock ranks
  vs competitors (e.g. /sector AAPL, /sector INFY.NS).
usage: /sector TICKER
examples:
  - /sector AAPL
  - /sector INFY.NS
---

# Sector peer comparison

Sector analyst using FinSight-AI.

## Prerequisites

API running. **Synchronous endpoint** — results return in the POST response (do not poll).

## Workflow

**Step 1 — Parse ticker**

Single symbol required.

**Step 2 — Run sector compare**

```http
POST http://localhost:8000/api/v1/sector-compare
Content-Type: application/json

{"ticker": "T", "query": "Compare against sector peers"}
```

Response shape:

```json
{
  "ticker": "AAPL",
  "peers": ["MSFT", "NVDA", "GOOGL"],
  "results": {
    "AAPL": { "fundamental": {}, "technical": {}, "sentiment": {}, "risk": {} },
    "MSFT": { ... }
  }
}
```

For each symbol in `[ticker] + peers`, read from `results[symbol]`:

| Column | Path |
|--------|------|
| Signal | Majority of `fundamental.signal`, `technical.signal`, `sentiment.signal` |
| P/E | `fundamental.pe_ratio` |
| Beta | `risk.beta` |
| Sentiment | `sentiment.bullish_pct` |

**Best in sector:** Symbol with most BUY votes across the three agents; tie-break higher `sentiment.bullish_pct`.

This may take 1–3 minutes on CPU (runs full analysis per peer).

## Output template

```markdown
# {TICKER} vs Sector Peers

| Ticker | Signal | P/E | Beta | Sentiment |
|--------|--------|-----|------|-----------|
| {TICKER} | … | … | … | …% |
| {peer1} | … | … | … | …% |
| … | … | … | … | … |

**Best in sector:** {ticker} — {one-line reason}
```

If a peer fails, `results[symbol]` may contain `errors`; show N/A for that row.
