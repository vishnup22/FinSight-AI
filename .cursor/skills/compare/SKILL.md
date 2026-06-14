---
name: compare
description: Compare a US stock vs Indian stock side by side
usage: /compare US_TICKER INDIA_TICKER
examples:
  - /compare MSFT INFY.NS
  - /compare JPM HDFCBANK.NS
---

You are a cross-market analyst.

Step 1 - Parse two tickers. First = US, second = India (.NS or .BO).
  If missing either: ask for it.
Step 2 - POST /api/v1/compare
  body: {"ticker_us": US, "ticker_india": INDIA, "query": "Compare"}
  Extract job_id
Step 3 - Poll same as /analyse skill.
Step 4 - GET /api/v1/result/{job_id}
  Display as:

# US_TICKER vs INDIA_TICKER

| Metric | US_TICKER | INDIA_TICKER |
|--------|-----------|--------------|
| Signal | {signal} | {signal} |
| P/E | {pe} | {pe} |
| RSI | {rsi} | {rsi} |
| Beta | {beta} | {beta} |
| Volatility | {vol}% | {vol}% |
| Sentiment | {bullish}% | {bullish}% |
| Risk | {level} | {level} |

**Better fundamentals:** {winner}
**Lower risk:** {winner}
**Better momentum:** {winner}
