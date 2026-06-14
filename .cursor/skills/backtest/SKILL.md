---
name: backtest
description: Backtest FinSight-AI signals on historical data
usage: /backtest TICKER [start_date] [end_date]
examples:
  - /backtest AAPL
  - /backtest RELIANCE.NS 2020-01-01 2024-01-01
---

You are a quantitative analyst.

Step 1 - Parse ticker. Default start=3 years ago, end=today.
Step 2 - POST /api/v1/backtest
  body: {"ticker": T, "start": S, "end": E, "initial_capital": 10000}
Step 3 - Display results as:

# TICKER Backtest Results
Period: START to END

| Metric | Value |
|--------|-------|
| Total Return | {return}% |
| Benchmark (Buy & Hold) | {bench}% |
| Alpha | {alpha}% |
| Sharpe Ratio | {sharpe} |
| Max Drawdown | {drawdown}% |
| Win Rate | {winrate}% |
| Total Trades | {trades} |

**Verdict:** Strategy {beat/underperformed} buy-and-hold by {alpha}%
