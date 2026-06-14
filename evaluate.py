from __future__ import annotations

from pathlib import Path

import pandas as pd
import yfinance as yf

from agents.fundamental_agent import FundamentalAgent
from agents.sentiment_agent import SentimentAgent
from core.memory import memory
from core.rag import rag_pipeline
from orchestrator import orchestrator


class Evaluator:
    def __init__(self) -> None:
        self.fundamental_agent = FundamentalAgent()
        self.sentiment_agent = SentimentAgent()

    def evaluate_fundamental(self, tickers: list[str] | None = None) -> dict:
        tickers = tickers or ["AAPL", "MSFT", "RELIANCE.NS", "INFY.NS"]
        correct = 0
        total = 0
        per_signal: dict[str, dict] = {
            signal: {"correct": 0, "total": 0} for signal in ("BUY", "HOLD", "SELL")
        }
        for ticker in tickers:
            info = {}
            try:
                info = yf.Ticker(ticker).info or {}
            except Exception:
                pass
            state = {"ticker_meta": {"symbol": ticker}, "info": info}
            state = self.fundamental_agent.run(state)
            predicted = state.get("fundamental", {}).get("signal", "HOLD")
            actual = self._price_change_label(ticker)
            total += 1
            per_signal[actual]["total"] += 1
            if predicted == actual:
                correct += 1
                per_signal[actual]["correct"] += 1
        accuracy = correct / total if total else 0.0
        return {
            "accuracy": accuracy,
            "correct": correct,
            "total": total,
            "per_signal": per_signal,
        }

    def evaluate_sentiment(self, n: int = 100) -> dict:
        path = Path("data/sentiment_dataset.csv")
        if not path.exists():
            return {"accuracy": 0.0, "n": 0}
        df = pd.read_csv(path).head(n)
        correct = 0
        total = 0
        for _, row in df.iterrows():
            text = row.get("text", "")
            expected = str(row.get("label", "")).lower()
            if not text or expected not in {"positive", "negative", "neutral"}:
                continue
            state = {"ticker_meta": {"symbol": "EVAL"}, "headlines": [text]}
            result = self.sentiment_agent.run(state).get("sentiment", {})
            predicted = self._sentiment_label(result)
            correct += int(predicted == expected)
            total += 1
        return {"accuracy": correct / total if total else 0.0, "n": total}

    def evaluate_report(self, ticker: str = "AAPL") -> dict:
        state = orchestrator.run(ticker, "Analyse for investment")
        report = state.get("report", "")
        sections = [
            "Executive Summary",
            "Fundamental Analysis",
            "Technical Analysis",
            "Sentiment Analysis",
            "Risk Assessment",
            "Final Recommendation",
        ]
        sections_found = sum((section in report for section in sections))
        ticker_mentioned = ticker.upper() in report.upper()
        numbers_grounded = 0
        fundamental = state.get("fundamental", {})
        for key in (
            "pe_ratio",
            "roe",
            "debt_equity",
            "revenue_growth",
            "gross_margin",
            "operating_margin",
        ):
            value = fundamental.get(key)
            if value is not None and str(value) in report:
                numbers_grounded += 1
        word_count = len(report.split())
        llm_score = state.get("report_evaluation", {}).get("overall", 0)
        passed = (
            sections_found == 6
            and ticker_mentioned
            and (numbers_grounded >= 3)
            and (word_count > 300)
        )
        return {
            "sections_found": sections_found,
            "ticker_mentioned": ticker_mentioned,
            "numbers_grounded": numbers_grounded,
            "word_count": word_count,
            "passed": passed,
            "llm_score": llm_score,
        }

    def evaluate_rag(self, ticker: str = "AAPL") -> dict:
        test_source = "evaluation_synthetic"
        rag_pipeline.ingest_text(
            f"{ticker} faces margin risk, competitive pressure, and demand cyclicality. Revenue outlook is supported by enterprise demand and product expansion. Growth drivers include operating leverage, recurring revenue, and international growth. Analysts cite valuation discipline, cash flow quality, and execution risk.",
            ticker=ticker,
            doc_type="evaluation",
            source=test_source,
        )
        questions = [
            f"What are key risks for {ticker}?",
            f"What is revenue outlook for {ticker}?",
            f"What are growth drivers for {ticker}?",
            f"What do analysts say about {ticker}?",
            f"What is the investment context for {ticker}?",
        ]
        answered = 0
        for question in questions:
            results = rag_pipeline.query(ticker, question, n_results=3)
            answered += int(bool(results))
        return {
            "queries_answered": answered,
            "total": len(questions),
            "passed": answered == len(questions),
        }

    def evaluate_memory(self) -> dict:
        first = orchestrator.run("AAPL", "Memory evaluation first run")
        second = orchestrator.run("AAPL", "Memory evaluation second run")
        memories = second.get("memory", {})
        past_signals = []
        for agent_memory in memories.values():
            for row in agent_memory.get("recent", []):
                if row.get("signal"):
                    past_signals.append(row["signal"])
        return {
            "memory_working": bool(first.get("memory")) and len(past_signals) >= 2,
            "past_signals": past_signals,
        }

    def run_all(self) -> dict:
        fundamental = self.evaluate_fundamental()
        sentiment = self.evaluate_sentiment()
        report = self.evaluate_report()
        rag = self.evaluate_rag()
        memory_result = self.evaluate_memory()
        results = {
            "fundamental": fundamental,
            "sentiment": sentiment,
            "report": report,
            "rag": rag,
            "memory": memory_result,
        }
        self._print_table(results)
        return results

    def _price_change_label(self, ticker: str) -> str:
        try:
            history = yf.Ticker(ticker).history(period="6mo")
            if history is None or history.empty or len(history) < 2:
                return "HOLD"
            start = float(history["Close"].iloc[0])
            end = float(history["Close"].iloc[-1])
            change = (end - start) / start
            if change > 0.1:
                return "BUY"
            if change < -0.1:
                return "SELL"
            return "HOLD"
        except Exception:
            return "HOLD"

    def _sentiment_label(self, result: dict) -> str:
        scores = {
            "positive": result.get("bullish_pct", 0),
            "negative": result.get("bearish_pct", 0),
            "neutral": result.get("neutral_pct", 0),
        }
        return max(scores, key=scores.get)

    def _print_table(self, results: dict) -> None:
        fundamental = results["fundamental"]
        sentiment = results["sentiment"]
        report = results["report"]
        rag = results["rag"]
        memory_result = results["memory"]
        fund_pct = fundamental["accuracy"] * 100
        sent_correct = round(sentiment["accuracy"] * sentiment["n"])
        sent_pct = sentiment["accuracy"] * 100
        report_status = "PASSED" if report["passed"] else "FAILED"
        memory_status = "WORKING" if memory_result["memory_working"] else "NOT WORKING"
        llm_score = report.get("llm_score", 0)
        print("╔══════════════════════════════════════╗")
        print("║   FINSIGHT-AI EVALUATION RESULTS    ║")
        print("╠══════════════════════════════════════╣")
        print(
            f"║ Fundamental:  {fundamental['correct']}/{fundamental['total']} ({fund_pct:.0f}%)".ljust(
                39
            )
            + "║"
        )
        print(
            f"║ Sentiment:    {sent_correct}/{sentiment['n']} ({sent_pct:.0f}%)".ljust(
                39
            )
            + "║"
        )
        print(f"║ Report:       {report_status} ({llm_score}/10)".ljust(39) + "║")
        print(
            f"║ RAG:          {rag['queries_answered']}/{rag['total']} queries".ljust(
                39
            )
            + "║"
        )
        print(f"║ Memory:       {memory_status}".ljust(39) + "║")
        print("╚══════════════════════════════════════╝")


if __name__ == "__main__":
    Evaluator().run_all()
