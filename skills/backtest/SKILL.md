---
name: backtest
description: >-
  Backtests FinSight-AI fundamental BUY/HOLD/SELL signals on historical price
  data. Use when the user asks to backtest, simulate, or test strategy performance
  for a ticker over a date range.
usage: /backtest TICKER [start_date] [end_date]
examples:
  - /backtest AAPL
  - /backtest RELIANCE.NS 2020-01-01 2024-01-01
---

# Backtest signals

Quantitative analyst using FinSight-AI.

## Prerequisites

API running. **Synchronous endpoint** — no job polling.

## Workflow

**Step 1 — Parse inputs**

- `TICKER`: required
- `start`: ISO date `YYYY-MM-DD`; default = 3 years before today
- `end`: ISO date `YYYY-MM-DD`; default = today
- **Constraints:** range must be **6 months to 5 years**; `end` must be after `start`

**Step 2 — Run backtest**

```http
POST http://localhost:8000/api/v1/backtest
Content-Type: application/json

{"ticker": "T", "start": "YYYY-MM-DD", "end": "YYYY-MM-DD", "initial_capital": 10000}
```

Response is immediate. Field mapping:

| Display | JSON key |
|---------|----------|
| Total return | `total_return_pct` |
| Benchmark (buy & hold) | `benchmark_return_pct` |
| Alpha | `alpha_pct` |
| Sharpe | `sharpe_ratio` |
| Max drawdown | `max_drawdown_pct` |
| Win rate | `win_rate_pct` |
| Total trades | `total_trades` |
| Period start | `start` |
| Period end | `end` |

**Verdict:** If `alpha_pct > 0` → strategy **beat** buy-and-hold by `{alpha_pct}%`; else **underperformed** by `{abs(alpha_pct)}%`.

On HTTP 400, show API `detail` (usually invalid date range).

## Output template

```markdown
# {TICKER} Backtest Results

Period: {start} to {end} · Initial capital: ${initial_capital}

| Metric | Value |
|--------|-------|
| Total Return | {total_return_pct}% |
| Benchmark (Buy & Hold) | {benchmark_return_pct}% |
| Alpha | {alpha_pct}% |
| Sharpe Ratio | {sharpe_ratio} |
| Max Drawdown | {max_drawdown_pct}% |
| Win Rate | {win_rate_pct}% |
| Total Trades | {total_trades} |

**Verdict:** Strategy {beat/underperformed} buy-and-hold by {alpha_pct}%
```
