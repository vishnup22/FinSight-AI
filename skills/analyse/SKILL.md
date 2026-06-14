---
name: analyse
description: >-
  Full FinSight-AI investment analysis for a single US or Indian stock. Runs
  five parallel agents (fundamental, technical, sentiment, risk, RAG) and
  synthesises a BUY/HOLD/SELL recommendation with an LLM narrative report. Use
  when the user asks to analyse, evaluate, research, or get a signal for a
  specific ticker (e.g. AAPL, RELIANCE.NS, NVDA). Prefer /compare for a
  two-stock side-by-side, /sector for peer benchmarking, or /backtest to test
  historical signal performance.
usage: /analyse TICKER [question]
examples:
  - /analyse AAPL
  - /analyse RELIANCE.NS Should I buy now?
  - /analyse NVDA What is the downside risk?
---

# Analyse — single stock investment report

See [reference.md](../reference.md) for field definitions, metric thresholds, and ticker formats.

---

## Prerequisites

```http
GET http://localhost:8000/health
```

Must return `{"status": "ok"}`. If not reachable:
> The FinSight-AI API is not running. Start it with `python backend/run.py` (or `make run`), then retry.

Do not proceed until the health check passes.

---

## Step 1 — Parse input

- **TICKER** (required): strip whitespace, uppercase. No suffix for US (`AAPL`); `.NS` for NSE (`RELIANCE.NS`); `.BO` for BSE.
- **QUESTION** (optional): the user's specific question. Default: `"Provide a full investment analysis."`
- If the ticker is missing, ask for it before continuing.

---

## Step 2 — Submit job

```http
POST http://localhost:8000/api/v1/analyse
Content-Type: application/json

{"ticker": "<TICKER>", "query": "<QUESTION>"}
```

Response: `{"job_id": "<uuid>", "status": "pending", "message": "..."}`

Save `job_id`. Tell the user:
> Analysis submitted for {TICKER}. This takes 20–60 s on CPU (longer if models are loading for the first time).

---

## Step 3 — Poll status

```http
GET http://localhost:8000/api/v1/status/{job_id}
```

Poll every 5 s. Narrate progress:

| Status | User message |
|--------|-------------|
| `pending` | "Waiting in queue…" |
| `running` | "Running agents — fundamental, technical, sentiment, risk, RAG…" |
| `completed` | Proceed to Step 4 |
| `failed` | Stop. Show the `error` field and say: "Analysis failed — check the ticker is valid and the API is running." |

---

## Step 4 — Fetch result

```http
GET http://localhost:8000/api/v1/result/{job_id}
```

---

## Step 5 — Compute overall signal

Majority vote across three agents only: `fundamental.signal`, `technical.signal`, `sentiment.signal`.
Plurality wins. Ties → `HOLD`. (`risk.signal` is not part of the vote.)

---

## Step 6 — Interpret every field

Do not print raw numbers without context. Apply the rules below.

**Fundamental**

- `pe_ratio` null → company is unprofitable or data is unavailable — note this, do not skip.
- Signal `confidence` < 60 → flag as low-confidence; mention the signal may not be reliable.
- `roe` is already in %. Negative → company is destroying equity value.
- `debt_equity` null → leverage data unavailable.
- `revenue_growth` null → insufficient history for growth calculation.

**Technical**

- If `headline_count` from sentiment is 0, `rsi_label` and `trend` carry more weight since sentiment is a default HOLD.
- `trend = strong_uptrend` means price > SMA50 > SMA200 (golden cross territory) — structurally bullish.
- `trend = strong_downtrend` means price < SMA50 < SMA200 (death cross) — structurally bearish.
- If last close is near `bollinger_upper`, price is extended — note mean-reversion risk.
- If last close is near `bollinger_lower`, price may find support — note potential bounce.

**Sentiment**

- `headline_count = 0`: no headlines were fetched (news API key missing or no recent coverage). The sentiment signal is a default `HOLD`, not a genuine neutral read — say this clearly.
- `bullish_pct > 80`: near-euphoric news coverage; contrarian caution warranted.
- `top_headlines`: surface up to 3 in the output if non-empty.

**Risk**

- `beta null`: benchmark data was unavailable; beta could not be computed.
- `sharpe_ratio null`: volatility was zero (no price variation in the window) or data insufficient.
- `var_95` is a decimal. Interpret as: "On the worst 1-in-20 trading days historically, this stock has lost {|var_95| * 100:.2f}% in a single session."
- `fx_risk = true`: stock is INR-denominated. USD-based investors absorb INR/USD exchange rate moves on top of equity volatility.

**Report evaluation**

- Only show if `report_evaluation.overall > 0`.
- `passed = false` (overall < 7): caution the user that the LLM narrative may be incomplete; the data table is the reliable source.

---

## Step 7 — Output

```markdown
# {TICKER} — Investment Analysis

**Overall signal: {BUY|HOLD|SELL}** ({vote count, e.g. "2 of 3 agents agree"})
_{One sentence summarising the primary reason behind the signal.}_

---

## Agent Signals

| Agent       | Signal   | Highlight metric                          |
|-------------|----------|-------------------------------------------|
| Fundamental | {signal} | P/E {pe or "N/A"} · Confidence {conf}%   |
| Technical   | {signal} | RSI {rsi} ({rsi_label}) · {trend}        |
| Sentiment   | {signal} | {bullish_pct}% bullish ({count} headlines)|
| Risk        | {risk_level} | Vol {vol*100:.1f}% · Beta {beta or "N/A"} |

---

## Fundamental Analysis

- **P/E ratio:** {pe or "N/A"} — {cheap/fair/growth-premium/expensive; or "unprofitable / data unavailable" if null}
- **Return on equity:** {roe}% — {interpretation from reference thresholds}
- **Debt/equity:** {de or "N/A"} — {conservative/moderate/highly leveraged; or "unavailable" if null}
- **Revenue growth:** {rg}% — {interpretation; or "unavailable" if null}
- **Gross margin:** {gm}% | **Operating margin:** {om}%
- **Signal:** {signal} (confidence {conf}%){" — low confidence, treat with caution" if conf < 60}
{If fundamental.explanation is non-empty: > _{explanation}_}

## Technical Analysis

- **RSI (14):** {rsi} — {rsi_label interpretation from reference}
- **MACD:** {macd_label} — {bullish = upward momentum building; bearish = momentum fading}
- **Trend:** {trend} — {interpretation from reference}
- **SMA 50 / SMA 200:** {sma_50} / {sma_200}
{If near bollinger band: - **Bollinger bands:** price near {upper/lower} band — {mean-reversion risk / potential support}}

## Sentiment Analysis

- **News flow:** {bullish_pct}% bullish · {bearish_pct}% bearish · {neutral_pct}% neutral ({count} headlines)
{If count = 0: > ⚠ No headlines fetched — sentiment signal is a default HOLD, not a genuine neutral read.}
{If top_headlines non-empty:
- **Top bullish headline:** "{top_headlines[0]}"}

## Risk Assessment

- **Beta:** {beta or "N/A"} — {interpretation from reference; note if null}
- **Annual volatility:** {vol*100:.1f}% ({risk_level})
- **Sharpe ratio:** {sharpe or "N/A"} — {interpretation from reference}
- **VaR (95%, 1-day):** {|var_95|*100:.2f}% — worst-case single-day loss expected 1 session in 20
- **FX risk:** {"Yes — INR/USD exposure for non-INR investors" if fx_risk else "No"}

---

## Full Report

{report — rendered as-is}

{If report_evaluation.overall > 0:
---
_Report quality score (LLM judge): **{overall}/10** — faithfulness {faithfulness} · completeness {completeness} · accuracy {accuracy} · clarity {clarity} · actionability {actionability}_
{If not passed: "_Score below 7 — treat the narrative as a draft; rely on the data table above._"}}

{If errors non-empty:
---
**Warnings** _(partial data)_
{errors as a bulleted list}}
```

---

## Error recovery

| Situation | Action |
|-----------|--------|
| `failed` status | Show error, suggest checking ticker format and API status |
| `pe_ratio` null | Note company may be unprofitable or data unavailable |
| `beta` null | Note benchmark unavailable; skip beta interpretation |
| `report_evaluation` absent | Skip the quality score section entirely |
| `errors` non-empty but status `completed` | Show warnings after the report; analysis is still valid |
