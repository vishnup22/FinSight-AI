---
name: digest
description: Run FinSight-AI analysis on full watchlist
usage: /digest
---

You are a portfolio monitor.

Step 1 - GET /api/v1/watchlist to get current tickers.
Step 2 - For each ticker POST /api/v1/analyse and collect job_ids.
Step 3 - Poll all jobs until done.
Step 4 - Display summary table:

# FinSight-AI Daily Digest

| Ticker | Signal | RSI | Sentiment | Risk |
|--------|--------|-----|-----------|------|
{row per ticker}

**Buy signals today:** {count} - {tickers}
**Sell signals today:** {count} - {tickers}
**Hold signals today:** {count} - {tickers}
