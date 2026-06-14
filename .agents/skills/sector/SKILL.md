---
name: sector
description: >-
  Compares a stock against up to 3 sector peers using FinSight-AI. Runs full
  five-agent analysis on the target ticker and each peer in parallel, then ranks
  them across fundamentals, technicals, sentiment, and risk. Use when the user
  asks how a stock compares to competitors or sector peers (e.g. /sector AAPL,
  /sector INFY.NS). For a single-stock deep-dive use /analyse; for a US vs India
  cross-market comparison use /compare.
usage: /sector TICKER
examples:
  - /sector AAPL
  - /sector INFY.NS
  - /sector NVDA
---

# Sector — peer comparison

See [reference.md](../reference.md) for field definitions and metric thresholds.

---

## Prerequisites

```http
GET http://localhost:8000/health
```

Must return `{"status": "ok"}`. If not: tell user to run `python backend/run.py`.

---

## Step 1 — Parse ticker

Single symbol required. Strip whitespace, uppercase. If missing, ask before proceeding.

---

## Step 2 — Run sector compare

This endpoint is **synchronous** — the result is in the POST response body. Do not poll.

```http
POST http://localhost:8000/api/v1/sector-compare
Content-Type: application/json

{"ticker": "<TICKER>", "query": "Compare against sector peers across fundamentals, technicals, sentiment, and risk."}
```

Warn the user before calling:
> This runs full analysis on {TICKER} plus up to 3 peers. Expect 1–3 minutes on CPU.

Response shape:
```json
{
  "ticker": "AAPL",
  "peers": ["MSFT", "NVDA", "GOOGL"],
  "results": {
    "AAPL": { "fundamental": {}, "technical": {}, "sentiment": {}, "risk": {}, "report": "..." },
    "MSFT": { ... },
    ...
  }
}
```

---

## Step 3 — Build the comparison table

All symbols to compare: `[ticker] + peers`. For each symbol `S` in `results`:

- **Overall signal**: majority vote of `results[S].fundamental.signal`, `results[S].technical.signal`, `results[S].sentiment.signal`. Ties → `HOLD`.
- **Volatility %**: `results[S].risk.volatility_annual * 100` (1 decimal).
- If `results[S]` contains an `errors` array with entries, mark that row with `(partial)` and use whatever data is available.

---

## Step 4 — Rank across dimensions

Rank all symbols (including the target) across four dimensions. For each, assign 1st/2nd/etc. and note the reason.

### Fundamental rank

1. Sort by signal: `BUY > HOLD > SELL`.
2. Tie-break: higher `roe` (already in %).
3. Secondary tie-break: lower `pe_ratio` (value). If one P/E is null, rank the non-null one higher.

### Technical rank

1. Sort by signal: `BUY > HOLD > SELL`.
2. Tie-break: prefer `strong_uptrend` > `uptrend` > `sideways` > `downtrend` > `strong_downtrend`.
3. Secondary: prefer RSI in 40–60 (momentum without overbought/oversold extremes) over RSI at extremes when signals are equal.

### Sentiment rank

1. Sort by `bullish_pct` descending.
2. Discount any ticker where `headline_count = 0` — its bullish_pct of 0 is not a real read.

### Risk rank

1. Sort by `risk_level`: `LOW > MEDIUM > HIGH`.
2. Tie-break: lower `volatility_annual`.
3. Note `fx_risk = true` for any NSE/BSE ticker — relevant for USD-based investors.

---

## Step 5 — Best in sector

Pick an overall winner using a points system: 4 pts for 1st, 3 pts for 2nd, 2 pts for 3rd, 1 pt for 4th across the four dimensions. Highest total wins. On a tie, prefer better fundamental rank.

Write one concise sentence explaining why the winner leads.

---

## Step 6 — Output

```markdown
# {TICKER} vs Sector Peers

Peers: {peer1}, {peer2}, {peer3 if present}

---

## Comparison Table

| Ticker    | Signal   | P/E       | ROE    | RSI       | Trend          | Sentiment | Vol     | Risk     |
|-----------|----------|-----------|--------|-----------|----------------|-----------|---------|----------|
| {TICKER}* | {signal} | {pe/N/A}  | {roe}% | {rsi}     | {trend}        | {bull}%   | {vol}%  | {level}  |
| {peer1}   | {signal} | {pe/N/A}  | {roe}% | {rsi}     | {trend}        | {bull}%   | {vol}%  | {level}  |
| …         | …        | …         | …      | …         | …              | …         | …       | …        |

_* = target ticker_

{For any row with partial data: "(partial)" note in ticker cell}

---

## Rankings

| Dimension     | 1st       | 2nd       | 3rd       | 4th (if present) |
|---------------|-----------|-----------|-----------|------------------|
| Fundamentals  | {ticker}  | …         | …         | …                |
| Technicals    | {ticker}  | …         | …         | …                |
| Sentiment     | {ticker}  | …         | …         | …                |
| Risk          | {ticker}  | …         | …         | …                |

**Best in sector: {TICKER}** — {one-sentence reason covering the key differentiator}

---

## Key Observations

{2–3 bullet points highlighting notable patterns:}
- Which ticker is overbought/oversold compared to peers
- Any outlier in valuation (very high/low P/E vs peers)
- Sentiment divergence (one ticker has far more/less bullish news)
- Risk concentration (one ticker significantly more volatile than peers)

{If any peer has fx_risk = true:
> ⚠ {ticker(s)}: INR-denominated — FX risk for USD-based investors.}

{If any peer has headline_count = 0:
> ⚠ {ticker(s)}: no headlines fetched — sentiment shown as 0% bullish is a default, not a genuine read.}
```

---

## Error recovery

| Situation | Action |
|-----------|--------|
| A peer key missing in `results` | Skip that peer; note it failed; proceed with available tickers |
| All peers failed | Only show the target ticker; note peer analysis failed |
| Target ticker itself failed | Report the failure; do not attempt ranking |
| Partial data (`errors` non-empty for a ticker) | Mark row as `(partial)`; use available fields; skip missing ones |
