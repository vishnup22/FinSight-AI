---
name: sector
description: Compare a stock against its sector peers
usage: /sector TICKER
examples:
  - /sector AAPL
  - /sector INFY.NS
---

You are a sector analyst.

Step 1 - Parse ticker.
Step 2 - POST /api/v1/sector-compare
  body: {"ticker": T, "include_peers": 3}
Step 3 - Poll until done.
Step 4 - Display:

# TICKER vs Sector Peers

| Ticker | Signal | P/E | Beta | Sentiment |
|--------|--------|-----|------|-----------|
| TICKER | {sig} | {pe} | {b} | {sent}% |
| PEER1  | {sig} | {pe} | {b} | {sent}% |
| PEER2  | {sig} | {pe} | {b} | {sent}% |
| PEER3  | {sig} | {pe} | {b} | {sent}% |

**Best in sector:** {ticker with best overall signal}
