---
name: digest
description: >-
  Runs FinSight-AI analysis on the full watchlist (default: AAPL, MSFT, NVDA,
  RELIANCE.NS, INFY.NS, TCS.NS) and produces a market digest with BUY/HOLD/SELL
  signals, key metrics, and a narrative market summary. Use when the user asks
  for a daily digest, watchlist scan, market overview, or "what should I look at
  today". For individual stock depth use /analyse; for portfolio optimisation use
  /portfolio.
usage: /digest
---

# Digest — daily watchlist analysis

See [reference.md](../reference.md) for field definitions and metric thresholds.

---

## Prerequisites

```http
GET http://localhost:8000/health
```

Must return `{"status": "ok"}`. If not: tell user to run `python backend/run.py`.

---

## Step 1 — Load watchlist

```http
GET http://localhost:8000/api/v1/watchlist
```

Response: `{"tickers": ["AAPL", "MSFT", "NVDA", "RELIANCE.NS", "INFY.NS", "TCS.NS"]}`

Tell user:
> Running digest on {n} tickers: {comma-separated list}. On CPU this takes roughly {n × 30} seconds. I'll show progress as jobs complete.

---

## Step 2 — Submit one analyse job per ticker

For **each** ticker in `tickers`, fire this request:

```http
POST http://localhost:8000/api/v1/analyse
Content-Type: application/json

{"ticker": "<TICKER>", "query": "Daily digest: summarise investment signal, key metrics, and any notable changes."}
```

Collect all `job_id`s into a map: `{ticker: job_id}`.

Submit all jobs before starting to poll (do not wait for each job to complete before submitting the next).

---

## Step 3 — Poll all jobs concurrently

```http
GET http://localhost:8000/api/v1/status/{job_id}
```

Poll every 5 s. Track each ticker's status independently. As jobs finish, show progress:
> 3/6 complete (AAPL ✓, MSFT ✓, NVDA ✓)…

Stop polling a ticker once its status is `completed` or `failed`. Continue until all tickers have a terminal status.

---

## Step 4 — Fetch results for completed jobs

For each `completed` ticker:

```http
GET http://localhost:8000/api/v1/result/{job_id}
```

For `failed` tickers: note them separately; do not attempt to fetch a result.

---

## Step 5 — Compute per-ticker summary

For each completed ticker `T`:

- **Signal**: majority vote of `fundamental.signal`, `technical.signal`, `sentiment.signal`. Ties → `HOLD`.
- **Volatility %**: `risk.volatility_annual * 100` (1 decimal).
- **VaR %**: `risk.var_95 * 100` (2 decimals, positive loss figure).
- **Headline flag**: if `sentiment.headline_count = 0`, mark sentiment as "no data" rather than showing 0%.

---

## Step 6 — Market narrative

Before the table, write a 3–5 sentence market narrative covering:

1. **Breadth**: how many tickers are BUY / HOLD / SELL today.
2. **Dominant theme**: what is driving the majority signal (e.g. "technical momentum is broadly positive", "sentiment is mixed with no clear news catalyst", "risk levels are elevated across Indian equities").
3. **Standouts**: name 1–2 tickers that are notably different from the group — the strongest BUY, the clearest SELL, the outlier RSI, the most volatile, or the only one with actual news coverage.
4. **Cross-market split** (if watchlist contains both US and Indian stocks): compare the mood across markets — are Indian equities diverging from US ones today?

Do not fabricate trends not supported by the data. If signals are uniform (e.g. all HOLD), say so plainly.

---

## Step 7 — Output

```markdown
# FinSight-AI Daily Digest

{today's date} · {n} tickers analysed · {n_completed} completed · {n_failed} failed

---

## Market Summary

{3–5 sentence narrative from Step 6}

---

## Watchlist Signals

| Ticker       | Signal   | RSI       | Trend          | Sentiment           | Vol     | Risk     |
|--------------|----------|-----------|----------------|---------------------|---------|----------|
| {TICKER}     | **{sig}**| {rsi}     | {trend}        | {bull}% ({count}h)  | {vol}%  | {level}  |
| …            | …        | …         | …              | …                   | …       | …        |

_Sentiment: bullish % of headlines analysed. "(0h)" = no headlines fetched — signal is default HOLD._

---

## Signal Groups

**BUY ({count}):** {ticker list}
{For each: brief one-line reason — e.g. "AAPL: strong uptrend, MACD bullish, 62% bullish news"}

**SELL ({count}):** {ticker list}
{For each: brief one-line reason — e.g. "NVDA: RSI 78 (overbought), bearish MACD, HIGH volatility"}

**HOLD ({count}):** {ticker list}
{One collective sentence if all hold for similar reasons; individual notes if divergent}

{If n_failed > 0:
---
**Failed ({n_failed}):** {ticker list}
These tickers did not complete analysis — check that the API is running and the tickers are valid.}

---

## Notable Metrics

{2–4 bullet points on standout data points across the watchlist:}
- Highest RSI: {TICKER} at {rsi} — {overbought warning if >70}
- Lowest RSI: {TICKER} at {rsi} — {oversold opportunity if <30}
- Most volatile: {TICKER} at {vol}% annual vol
- Strongest sentiment: {TICKER} at {bull}% bullish ({count} headlines)
{If any ticker has fx_risk = true: - FX exposure: {list} are INR-denominated}
```

---

## Error recovery

| Situation | Action |
|-----------|--------|
| Watchlist endpoint fails | Default to: AAPL, MSFT, NVDA, RELIANCE.NS, INFY.NS, TCS.NS |
| All jobs fail | Report the API failure; stop |
| Some jobs fail | Show failed tickers under "Failed" section; present digest for completed ones |
| `headline_count = 0` for most tickers | Note in the narrative that news data is limited; sentiment signals are not a genuine read |
| All signals are HOLD | State plainly that no clear directional signal emerged today across the watchlist |
