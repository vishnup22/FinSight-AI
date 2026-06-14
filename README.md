# FinSight-AI — Multi-Market Investment Analysis System

A multi-agent Python system that analyzes US (NYSE/NASDAQ) and Indian (NSE/BSE) equities. Specialized agents collect data, run fundamental/technical/sentiment/risk analysis, and synthesize a structured investment report with optional fine-tuned FinBERT and Phi models.

## Repository layout

```text
finance-agents/
├── agents/           # Analysis agents (data, fundamental, technical, sentiment, risk, RAG, report)
├── backend/          # FastAPI app (routers, models, middleware)
├── core/             # Config, storage, RAG, memory, models, backtest, scheduler
├── tools/            # Market data, news, currency, sector peers
├── finetune/         # Dataset builders and fine-tuning scripts
├── skills/           # Agent skill pack (canonical — edit here)
├── .cursor/skills/   # Cursor copy (run: make sync-skills)
├── .agents/skills/   # Codex copy (run: make sync-skills)
├── tests/            # Pytest suite
├── scripts/          # Utility scripts (skill sync)
├── data/             # Generated datasets and local stores (gitignored artifacts)
├── app.py            # Streamlit UI
├── orchestrator.py   # Multi-agent pipeline
├── state.py          # Shared agent state schema
├── CLAUDE.md         # Claude Code skill index
└── AGENTS.md         # Codex agent index
```

## Quick start

```bash
pip install -r requirements.txt
cp .env.example .env    # add NEWS_API_KEY
python check_env.py
python backend/run.py   # API on :8000
```

Streamlit UI (optional second terminal): `streamlit run app.py`

Agent skills: see `CLAUDE.md`. After editing skills in `skills/`, run `make sync-skills`.

## Architecture

The pipeline is orchestrated by `Orchestrator`, which runs agents in sequence and parallel:

| Agent | Role |
|-------|------|
| **DataCollectorAgent** | Fetches price history, financials, benchmark data, FX rates, and news headlines |
| **FundamentalAgent** | Evaluates P/E, ROE, debt/equity, revenue growth; outputs BUY/HOLD/SELL via FinBERT or rules |
| **TechnicalAgent** | Computes RSI, MACD, Bollinger Bands, SMAs; derives trend and signal |
| **SentimentAgent** | Classifies news headlines with FinBERT; aggregates bullish/bearish percentages |
| **RiskAgent** | Calculates beta, annualized volatility, Sharpe ratio, VaR, and risk level |
| **ReportAgent** | Generates a markdown investment report via fine-tuned Phi or template fallback |

```text
Ticker -> DataCollector -> [Fundamental | Technical | Sentiment | Risk] -> Report -> AgentState
```

## Models

- **ProsusAI/finbert Signal** (`./models/finbert-signal`): Fine-tuned for BUY/HOLD/SELL signal classification.
- **ProsusAI/finbert Sentiment** (`./models/finbert-sentiment`): Fine-tuned for positive/negative/neutral headline scoring. Falls back to `ProsusAI/finbert` if not present.
- **microsoft/Phi-3.5-mini-instruct Report** (`./models/phi35-finance-report`): QLoRA fine-tuned with Unsloth for structured markdown report generation. Template fallback when model is unavailable.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and add:

- `NEWS_API_KEY` from newsapi.org
- `HF_FINBERT_SIGNAL` HuggingFace Hub repo for the signal classifier
- `HF_FINBERT_SENTIMENT` HuggingFace Hub repo for the sentiment classifier
- `HF_PHI_REPORT` HuggingFace Hub repo for the Phi report generator
- `HF_TOKEN` Hugging Face token for pushing fine-tuned models
- `HF_USERNAME` Hugging Face username for Colab fine-tuning pushes

## Fine-Tuning

Run these commands locally to create datasets:

```bash
python finetune/create_fundamental_dataset.py
python finetune/create_forward_return_dataset.py
python finetune/create_sentiment_dataset.py
python finetune/create_report_dataset.py
```

Then run the fine-tuning scripts on Google Colab with a T4 GPU:

```bash
python finetune/finetune_finbert_signal.py
python finetune/finetune_finbert_sentiment.py
python finetune/finetune_llama_report.py
```

## Fine-tuning on Google Colab

Step 1: Run locally to create datasets

```bash
python finetune/create_fundamental_dataset.py
python finetune/create_forward_return_dataset.py
python finetune/create_report_dataset.py
```

Step 2: Upload to Google Colab

```text
Open colab.research.google.com
Upload finetune/finetune_finbert_signal.py as a notebook
Runtime -> Change runtime type -> T4 GPU (free)
Run all cells
```

Before training in Colab, set your HuggingFace username:

```python
%env HF_USERNAME=your-hf-username
```

Step 3: Models auto-save to Google Drive and push to HuggingFace Hub.

Step 4: Set HF model names in `.env` file.

Step 5: Run locally. Agents auto-download from HuggingFace Hub on first run.

## Running without fine-tuned models

The system runs in fallback mode using rule-based logic and pretrained `ProsusAI/finbert`. All agents still work, just less accurate.

Run:

```bash
python backend/run.py
```

## Running the App

```bash
streamlit run app.py
```

Use the sidebar to enter a ticker, select analysis mode, and click **Run Analysis**.

## Running Evaluation

```bash
python evaluate.py
```

## Supported Stocks

| Market | Format | Examples |
|--------|--------|----------|
| US (NYSE/NASDAQ) | No suffix | `AAPL`, `MSFT`, `GOOGL` |
| NSE (India) | `.NS` suffix | `RELIANCE.NS`, `TCS.NS`, `INFY.NS` |
| BSE (India) | `.BO` suffix | `RELIANCE.BO`, `TCS.BO` |

## Tech Stack

| Library | Purpose |
|---------|---------|
| yfinance | Price, fundamentals, benchmarks, and FX data |
| pandas-ta | Technical indicators |
| transformers / peft / trl | Fine-tuning and inference |
| unsloth / bitsandbytes | QLoRA Phi fine-tuning |
| feedparser / requests | News retrieval |
| streamlit / plotly | Interactive UI and charts |
| scikit-learn | Evaluation metrics |
| HuggingFace Hub | Fine-tuned model storage and download |
| python-dotenv | Environment variable management |

## Disclaimer

This system is for educational and research purposes only. It does not constitute financial advice. Always consult a qualified financial advisor before making investment decisions.
