# FinSight-AI — Shared API Reference

Base URL: `http://localhost:8000`

## Start the server

```bash
python backend/run.py   # or: make run
```

Health check: `GET /health` → `{"status": "ok", ...}`
If the API is not reachable, tell the user to start it and do not proceed.

---

## Async job pattern (analyse, compare, portfolio)

1. `POST` endpoint → `{"job_id": "<uuid>", "status": "pending", "message": "..."}`
2. Poll `GET /api/v1/status/{job_id}` every 5 s
   - `pending` → waiting in queue
   - `running` → agents executing
   - `completed` → fetch result
   - `failed` → show `error` field; stop
3. `GET /api/v1/result/{job_id}` → full result object

## Sync endpoints (backtest, sector-compare)

Respond immediately on the POST. No polling required.

---

## Single-stock result fields

All paths are relative to the result object (or per-side object for `/compare`).

### Ticker metadata
| Field | Path | Notes |
|-------|------|-------|
| Symbol | `ticker_meta.symbol` | Normalised ticker |
| Market | `ticker_meta.market` | `US`, `NSE`, or `BSE` |
| Currency | `ticker_meta.currency` | `USD`, `INR`, etc. |

### Fundamental agent (`fundamental.*`)
| Field | Path | Unit | Notes |
|-------|------|------|-------|
| Signal | `fundamental.signal` | `BUY/HOLD/SELL` | FinBERT or rule-based |
| Confidence | `fundamental.confidence` | % (0–100) | Model certainty |
| P/E ratio | `fundamental.pe_ratio` | ratio | `null` if unavailable |
| Return on equity | `fundamental.roe` | % | Already multiplied by 100 |
| Debt/equity | `fundamental.debt_equity` | ratio | `null` if unavailable |
| Revenue growth | `fundamental.revenue_growth` | % | Already multiplied by 100 |
| Gross margin | `fundamental.gross_margin` | % | Already multiplied by 100 |
| Operating margin | `fundamental.operating_margin` | % | Already multiplied by 100 |
| Explanation | `fundamental.explanation` | string | SHAP-style rationale |

### Technical agent (`technical.*`)
| Field | Path | Notes |
|-------|------|-------|
| Signal | `technical.signal` | `BUY/HOLD/SELL` |
| RSI (14) | `technical.rsi` | 0–100; >70 overbought, <30 oversold |
| RSI label | `technical.rsi_label` | `overbought / neutral / oversold` |
| MACD line | `technical.macd_line` | raw value |
| MACD signal line | `technical.macd_signal_line` | raw value |
| MACD label | `technical.macd_label` | `bullish / bearish / neutral` |
| Trend | `technical.trend` | `strong_uptrend / uptrend / sideways / downtrend / strong_downtrend` |
| SMA 50 | `technical.sma_50` | price level |
| SMA 200 | `technical.sma_200` | price level |
| Bollinger upper | `technical.bollinger_upper` | price level |
| Bollinger lower | `technical.bollinger_lower` | price level |

### Sentiment agent (`sentiment.*`)
| Field | Path | Unit | Notes |
|-------|------|------|-------|
| Signal | `sentiment.signal` | `BUY/HOLD/SELL` | BUY if bullish >55%, SELL if bearish >55% |
| Bullish % | `sentiment.bullish_pct` | % | |
| Bearish % | `sentiment.bearish_pct` | % | |
| Neutral % | `sentiment.neutral_pct` | % | |
| Headlines count | `sentiment.headline_count` | int | 0 = no news fetched |
| Top headlines | `sentiment.top_headlines` | list[str] | Up to 3 most bullish |

### Risk agent (`risk.*`)
| Field | Path | Unit | Notes |
|-------|------|------|-------|
| Risk level | `risk.risk_level` | `LOW/MEDIUM/HIGH` | Based on annual vol thresholds: <20% LOW, 20–35% MEDIUM, >35% HIGH |
| Signal | `risk.signal` | `HOLD` or `SELL` | SELL only when HIGH risk — **not** part of majority vote |
| Beta | `risk.beta` | ratio | vs market benchmark; `null` if benchmark unavailable |
| Annual volatility | `risk.volatility_annual` | decimal | Multiply by 100 for % |
| Sharpe ratio | `risk.sharpe_ratio` | ratio | Risk-free rate = 5%; `null` if not calculable |
| VaR 95% (daily) | `risk.var_95` | decimal | Multiply by 100 for %; 5th percentile of daily returns |
| FX risk | `risk.fx_risk` | bool | `true` for NSE/BSE stocks (INR exposure) |

### Report and evaluation
| Field | Path | Notes |
|-------|------|-------|
| Report markdown | `report` | Full LLM or template report |
| Eval overall | `report_evaluation.overall` | 1–10; ≥7 = passed |
| Eval passed | `report_evaluation.passed` | bool |
| Faithfulness | `report_evaluation.faithfulness` | 1–10 |
| Completeness | `report_evaluation.completeness` | 1–10 |
| Accuracy | `report_evaluation.accuracy` | 1–10 |
| Clarity | `report_evaluation.clarity` | 1–10 |
| Actionability | `report_evaluation.actionability` | 1–10 |

### Errors
| Field | Path | Notes |
|-------|------|-------|
| Errors | `errors` | list[str]; non-empty = partial failures |

---

## Majority vote (overall signal)

Count votes from `fundamental.signal`, `technical.signal`, `sentiment.signal` only.
`risk.signal` is **not** included. Plurality wins. Ties → `HOLD`.

---

## Metric interpretation quick-reference

| Metric | Threshold | Label |
|--------|-----------|-------|
| P/E | <10 | Cheap / value |
| P/E | 10–25 | Fair value |
| P/E | 25–50 | Growth premium |
| P/E | >50 | Expensive |
| ROE | >20% | Excellent |
| ROE | 10–20% | Solid |
| ROE | <10% | Weak |
| D/E | <0.5 | Conservatively financed |
| D/E | 0.5–1.5 | Moderate leverage |
| D/E | >1.5 | Highly leveraged |
| RSI | <30 | Oversold — potential bounce |
| RSI | 30–70 | Normal range |
| RSI | >70 | Overbought — watch for pullback |
| Sharpe | <0 | Below risk-free rate |
| Sharpe | 0–1 | Poor |
| Sharpe | 1–2 | Good |
| Sharpe | >2 | Excellent |
| Beta | <0.8 | Defensive |
| Beta | 0.8–1.2 | Market-correlated |
| Beta | >1.5 | High volatility amplifier |

---

## Ticker formats

| Market | Format | Example |
|--------|--------|---------|
| US (NYSE/NASDAQ) | No suffix | `AAPL`, `MSFT` |
| NSE (India) | `.NS` suffix | `RELIANCE.NS`, `INFY.NS` |
| BSE (India) | `.BO` suffix | `RELIANCE.BO` |
