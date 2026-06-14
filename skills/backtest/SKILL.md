---
name: backtest
description: >-
  Backtests FinSight-AI fundamental BUY/HOLD/SELL signals against historical
  price data for a single ticker. Rebalances monthly using the fundamental
  agent's signal, then compares total return vs a buy-and-hold benchmark.
  Use when the user asks to backtest, simulate, or evaluate historical strategy
  performance for a ticker over a date range. For live analysis use /analyse;
  for portfolio-level optimisation use /portfolio.
usage: /backtest TICKER [start_date] [end_date]
examples:
  - /backtest AAPL
  - /backtest RELIANCE.NS 2020-01-01 2024-01-01
  - /backtest NVDA 2021-06-01 2024-06-01
---

# Backtest — historical signal performance

See [reference.md](../reference.md) for ticker formats.

---

## Prerequisites

```http
GET http://localhost:8000/health
```

Must return `{"status": "ok"}`. If not: tell user to run `python backend/run.py`.

---

## Step 1 — Parse inputs

- **TICKER** (required): strip whitespace, uppercase.
- **start** (optional): ISO date `YYYY-MM-DD`. Default = 3 years before today.
- **end** (optional): ISO date `YYYY-MM-DD`. Default = today.

**Hard constraints enforced by the API:**

| Rule | Detail |
|------|--------|
| Minimum range | 6 months (183 days) |
| Maximum range | 5 years (1827 days) |
| Order | `end` must be after `start` |

If the user provides a range outside these bounds, correct it to the nearest valid range and tell them what you changed before proceeding.

---

## Step 2 — Run backtest

This endpoint is **synchronous** — it returns a result directly; do not poll.

```http
POST http://localhost:8000/api/v1/backtest
Content-Type: application/json

{
  "ticker": "<TICKER>",
  "start": "<YYYY-MM-DD>",
  "end": "<YYYY-MM-DD>",
  "initial_capital": 10000
}
```

On HTTP 400: show the API `detail` field verbatim and stop.
On HTTP 500 or timeout: tell the user the backtest failed and suggest checking the ticker.

---

## Step 3 — Interpret results

### Field reference

| Field | Unit | Notes |
|-------|------|-------|
| `total_return_pct` | % | Strategy return on initial capital |
| `benchmark_return_pct` | % | Simple buy-and-hold return over same period |
| `alpha_pct` | % | `total_return_pct - benchmark_return_pct`; positive = strategy beat buy-and-hold |
| `final_value` | currency | Ending portfolio value |
| `max_drawdown_pct` | % (negative) | Worst peak-to-trough decline during the period |
| `win_rate_pct` | % | % of completed SELL trades where exit price > entry price |
| `total_trades` | int | Number of BUY + SELL executions (monthly rebalance) |
| `sharpe_ratio` | ratio | Annualised from monthly returns (×√12); risk-free rate assumed 0 |

### Statistical reliability

The backtest rebalances monthly, so the number of trades is bounded by the number of months in the range. **Flag low trade counts:**

| Total trades | Note |
|-------------|------|
| < 4 | "Fewer than 4 trades — result is statistically unreliable; treat as illustrative only." |
| 4–10 | "Limited sample size — interpret with caution." |
| > 10 | No note required. |

### Interpreting alpha

- `alpha_pct > 0`: the fundamental signal strategy **outperformed** buy-and-hold.
- `alpha_pct < 0`: the strategy **underperformed** buy-and-hold. Note: underperformance does not mean the signals were wrong — it may reflect missed compounding or trading costs (the backtest assumes zero commission).
- Large positive alpha (> 10%) over a short period may reflect look-ahead bias or data artefacts — note this.

### Sharpe ratio

- < 0: strategy return is below the risk-free rate — negative risk-adjusted return.
- 0–1: poor.
- 1–2: good.
- > 2: excellent.

The Sharpe here is computed on monthly portfolio values (×√12 to annualise). It reflects return smoothness, not just total return.

### Max drawdown

Interpret severity:

| Drawdown | Severity |
|----------|----------|
| 0% to -10% | Mild |
| -10% to -20% | Moderate |
| -20% to -40% | Severe |
| < -40% | Extreme — high-risk strategy or period |

### Win rate

Win rate only counts completed round-trips (BUY then SELL). If `total_trades` is low, win rate is unreliable even if it looks good.

---

## Step 4 — Output

```markdown
# {TICKER} — Backtest Results

Period: {start} to {end} · Initial capital: $10,000 · Benchmark: buy-and-hold {TICKER}

| Metric                  | Value                  |
|-------------------------|------------------------|
| Strategy return         | {total_return_pct}%    |
| Buy-and-hold return     | {benchmark_return_pct}%|
| Alpha                   | {alpha_pct:+.2f}%      |
| Final portfolio value   | ${final_value:,.2f}    |
| Sharpe ratio            | {sharpe_ratio}         |
| Max drawdown            | {max_drawdown_pct}%    |
| Win rate                | {win_rate_pct}%        |
| Total trades            | {total_trades}         |

**Verdict:** The strategy {beat / underperformed} buy-and-hold by {|alpha_pct|:.2f}% over {period length in months} months.

{If total_trades < 4:
> ⚠ Only {total_trades} trade(s) executed — result is statistically unreliable. Extend the date range for a meaningful backtest.}
{Else if total_trades <= 10:
> ℹ Limited sample ({total_trades} trades) — interpret results with caution.}

**Sharpe:** {sharpe_ratio} — {interpretation}
**Max drawdown:** {max_drawdown_pct}% — {severity interpretation}

**How the strategy works:** Each month, the fundamental agent evaluates {TICKER}'s P/E, ROE, debt, and revenue growth. A BUY signal moves 100% of capital into the stock; a SELL signal exits to cash; HOLD holds the current position. No commission or slippage is modelled.

{If alpha_pct > 10 and period is short (< 18 months):
> ⚠ Large alpha over a short period may reflect a favourable sample window rather than persistent edge. Consider backtesting over a longer range.}
```

---

## Error recovery

| Situation | Action |
|-----------|--------|
| HTTP 400 | Show `detail` field; correct invalid dates if possible and retry |
| HTTP 500 | Report failure; ask user to verify ticker has price history in the requested range |
| `total_trades = 0` | Explain no trades were triggered — all signals were HOLD; result equals buy-and-hold |
| `win_rate_pct = 0` with low trades | Note insufficient trade count, not a meaningful win rate |
