---
name: compare
description: >-
  Side-by-side investment comparison of a US stock vs an Indian stock using
  FinSight-AI. Runs full five-agent analysis on both tickers in parallel and
  produces a structured verdict across fundamentals, technicals, sentiment, risk,
  and cross-market context. Use when the user wants to decide between a US and
  Indian equity (e.g. MSFT vs INFY.NS, JPM vs HDFCBANK.NS). For single-stock
  depth use /analyse; for peer benchmarking within one market use /sector.
usage: /compare US_TICKER INDIA_TICKER
examples:
  - /compare MSFT INFY.NS
  - /compare JPM HDFCBANK.NS
  - /compare NVDA TCS.NS
---

# Compare — US vs Indian stock

See [reference.md](../reference.md) for field definitions, metric thresholds, and ticker formats.

---

## Prerequisites

```http
GET http://localhost:8000/health
```

Must return `{"status": "ok"}`. If not: tell user to run `python backend/run.py`.

---

## Step 1 — Parse tickers

- First argument: US ticker — no suffix (e.g. `MSFT`, `JPM`).
- Second argument: Indian ticker — must end in `.NS` (NSE) or `.BO` (BSE).
- If either is ambiguous (no suffix on the second ticker), ask the user to confirm the exchange.
- If either ticker is missing, ask before proceeding.

---

## Step 2 — Submit comparison job

```http
POST http://localhost:8000/api/v1/compare
Content-Type: application/json

{
  "ticker_us": "<US_TICKER>",
  "ticker_india": "<INDIA_TICKER>",
  "query": "Compare these two investments across fundamentals, technicals, sentiment, and risk."
}
```

Response: `{"job_id": "<uuid>", "status": "pending", "message": "..."}`

Tell user:
> Running parallel analysis on {US_TICKER} and {INDIA_TICKER}. Expect 30–90 s on CPU.

---

## Step 3 — Poll status

```http
GET http://localhost:8000/api/v1/status/{job_id}
```

Every 5 s. On `failed`, show `error` and stop.

---

## Step 4 — Fetch result

```http
GET http://localhost:8000/api/v1/result/{job_id}
```

Result shape:
```json
{
  "us":    { "fundamental": {}, "technical": {}, "sentiment": {}, "risk": {}, "report": "..." },
  "india": { "fundamental": {}, "technical": {}, "sentiment": {}, "risk": {}, "report": "..." },
  "query": "..."
}
```

If `us` or `india` key is null/missing: report that side failed, show its `errors` array if present, and present only the available side.

---

## Step 5 — Compute per-side summary

For each side `M` in `{us, india}`:

- **Overall signal**: majority vote of `M.fundamental.signal`, `M.technical.signal`, `M.sentiment.signal`. Ties → `HOLD`.
- **Volatility %**: `M.risk.volatility_annual * 100` (1 decimal).
- **VaR %**: `M.risk.var_95 * 100` (2 decimals, show as positive loss figure).
- **Sentiment note**: if `M.sentiment.headline_count = 0`, the sentiment signal is default HOLD, not a real read — flag this.

---

## Step 6 — Determine verdicts

Evaluate three dimensions. For each, pick a winner and write one sentence explaining why.

### Better fundamentals

1. Compare overall signals: `BUY > HOLD > SELL`. Prefer higher-ranked.
2. Tie: prefer lower `pe_ratio` if both are non-null and profitable.
3. Still tied: prefer higher `roe`.
4. If one P/E is null (unprofitable) and the other is not, prefer the profitable one.
5. If both P/Es are null, call it a tie — note lack of profitability data.

### Lower risk

1. Prefer lower `risk.volatility_annual`.
2. If difference < 3 percentage points (effectively equal), call it a tie.
3. Always note: if the Indian ticker has `risk.fx_risk = true`, USD-based investors absorb INR/USD currency moves on top of equity volatility. Even if raw volatility is similar, the Indian stock carries additional FX risk for non-INR investors.
4. Prefer lower `risk.risk_level` (`LOW > MEDIUM > HIGH`) as a secondary check.

### Better momentum

1. Prefer `technical.signal = BUY`.
2. Tied at BUY or both HOLD: prefer higher RSI provided both RSI < 70 (momentum without overbought). If one RSI > 70, prefer the other.
3. Prefer `strong_uptrend` over `uptrend` over `sideways` when signals are equal.
4. Note if one ticker is in a death cross (`strong_downtrend`) — structurally bearish regardless of short-term signal.

---

## Step 7 — Cross-market context paragraph

Always include 2–3 sentences covering:

- **Currency**: Indian equities are INR-denominated. USD/EUR/GBP investors take on INR/USD currency risk. This can amplify or offset equity returns.
- **Market structure**: NSE/BSE operate on IST (UTC+5:30); NYSE/NASDAQ on EST (UTC-5). Liquidity profiles, settlement cycles (T+1 in the US, T+1 in India), and circuit breakers differ.
- **Sector equivalence**: note whether the two companies are genuinely comparable (same business, different geography) or whether the comparison is cross-sector.

---

## Step 8 — Output

```markdown
# {US_TICKER} vs {INDIA_TICKER} — Cross-Market Comparison

**{US_TICKER}:** {BUY|HOLD|SELL} | **{INDIA_TICKER}:** {BUY|HOLD|SELL}

---

## Head-to-Head

| Metric                       | {US_TICKER}       | {INDIA_TICKER}    |
|------------------------------|-------------------|-------------------|
| Overall signal               | **{signal}**      | **{signal}**      |
| P/E ratio                    | {pe or "N/A"}     | {pe or "N/A"}     |
| Return on equity             | {roe}%            | {roe}%            |
| Revenue growth               | {rg}%             | {rg}%             |
| Operating margin             | {om}%             | {om}%             |
| RSI (14)                     | {rsi} ({label})   | {rsi} ({label})   |
| Trend                        | {trend}           | {trend}           |
| MACD                         | {macd_label}      | {macd_label}      |
| Sentiment (bullish)          | {bullish_pct}%    | {bullish_pct}%    |
| Headlines analysed           | {count}           | {count}           |
| Annual volatility            | {vol*100:.1f}%    | {vol*100:.1f}%    |
| Beta                         | {beta or "N/A"}   | {beta or "N/A"}   |
| Sharpe ratio                 | {sharpe or "N/A"} | {sharpe or "N/A"} |
| VaR (95%, 1-day)             | {|var|*100:.2f}%  | {|var|*100:.2f}%  |
| Risk level                   | {risk_level}      | {risk_level}      |
| FX risk (for USD investors)  | No                | Yes (INR/USD)     |

{If either side has headline_count = 0:
> ⚠ {TICKER}: no headlines fetched — sentiment signal is a default HOLD.}

---

## Verdict

**Better fundamentals:** {TICKER} — {one-sentence reason}
**Lower risk:** {TICKER} — {one-sentence reason, always mentioning FX if India wins or ties}
**Better momentum:** {TICKER} — {one-sentence reason}

## Cross-Market Context

{2–3 sentences on currency, market structure, and sector comparability.}

---

## Individual Reports

<details>
<summary>{US_TICKER} full report</summary>

{us.report}

</details>

<details>
<summary>{INDIA_TICKER} full report</summary>

{india.report}

</details>

{If either side has errors:
---
**Warnings**
- {US_TICKER}: {errors or "none"}
- {INDIA_TICKER}: {errors or "none"}}
```

---

## Error recovery

| Situation | Action |
|-----------|--------|
| One side `null` in result | Show available side only; note the other failed |
| Both `pe_ratio` null | Note neither company has profitability data; skip P/E comparison |
| `headline_count = 0` on either side | Note sentiment is default HOLD; weight technical/fundamental more |
| `beta` null on either side | Skip beta row or show N/A; do not omit the row |
