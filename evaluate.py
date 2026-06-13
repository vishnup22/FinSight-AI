"""Evaluation utilities for agent quality assessment."""

from __future__ import annotations

import yfinance as yf
from sklearn.metrics import accuracy_score, f1_score

from agents.fundamental_agent import FundamentalAgent
from agents.report_agent import ReportAgent, assemble_report_data
from agents.sentiment_agent import SentimentAgent
from orchestrator import Orchestrator
from state import AgentState


def _momentum_ground_truth(ticker: str) -> str:
    """
    Derive a simple momentum-based label from 6-month price change.

    Args:
        ticker: Yahoo Finance symbol.

    Returns:
        BUY, HOLD, or SELL label.
    """
    try:
        history = yf.Ticker(ticker).history(period="6mo")
        if history is None or len(history) < 2:
            return "HOLD"
        start = float(history["Close"].iloc[0])
        end = float(history["Close"].iloc[-1])
        change = (end - start) / start
        if change > 0.10:
            return "BUY"
        if change < -0.10:
            return "SELL"
        return "HOLD"
    except Exception:
        return "HOLD"


class Evaluator:
    """Evaluates fundamental, sentiment, and report agents against benchmarks."""

    def __init__(self) -> None:
        """Initialize agents and orchestrator for evaluation runs."""
        self.fundamental_agent = FundamentalAgent()
        self.sentiment_agent = SentimentAgent()
        self.report_agent = ReportAgent()
        self.orchestrator = Orchestrator()

    def evaluate_fundamental_agent(self, test_tickers: list[str]) -> dict:
        """
        Compare fundamental signals against momentum ground truth.

        Args:
            test_tickers: List of ticker symbols to evaluate.

        Returns:
            Dict with accuracy, per_class_f1, and n_samples.
        """
        y_true: list[str] = []
        y_pred: list[str] = []

        for ticker in test_tickers:
            try:
                ground = _momentum_ground_truth(ticker)
                state = self.orchestrator.run(ticker, "Evaluate fundamentals")
                pred = state.get("fundamental", {}).get("signal", "HOLD")
                y_true.append(ground)
                y_pred.append(pred)
            except Exception:
                continue

        if not y_true:
            return {"accuracy": 0.0, "per_class_f1": {}, "n_samples": 0}

        labels = ["BUY", "HOLD", "SELL"]
        accuracy = float(accuracy_score(y_true, y_pred))
        f1_vals = f1_score(y_true, y_pred, labels=labels, average=None, zero_division=0)
        per_class_f1 = {label: float(val) for label, val in zip(labels, f1_vals)}

        return {
            "accuracy": accuracy,
            "per_class_f1": per_class_f1,
            "n_samples": len(y_true),
        }

    def evaluate_sentiment_agent(self, headlines_with_labels: list[dict]) -> dict:
        """
        Measure sentiment classification accuracy on labelled headlines.

        Args:
            headlines_with_labels: List of dicts with text and label keys.

        Returns:
            Dict with accuracy score.
        """
        if not headlines_with_labels:
            return {"accuracy": 0.0}

        correct = 0
        total = 0

        for item in headlines_with_labels:
            text = item.get("text", "")
            expected = item.get("label", "").lower()
            if not text or not expected:
                continue

            state = {"headlines": [text]}
            result = self.sentiment_agent.run(state)
            sentiment = result.get("sentiment", {})

            if expected == "positive" and sentiment.get("bullish_pct", 0) > 50:
                correct += 1
            elif expected == "negative" and sentiment.get("bearish_pct", 0) > 50:
                correct += 1
            elif expected == "neutral" and sentiment.get("neutral_pct", 0) >= sentiment.get("bullish_pct", 0):
                correct += 1
            total += 1

        accuracy = float(correct / total) if total else 0.0
        return {"accuracy": accuracy}

    def evaluate_report_agent(self, state: AgentState) -> dict:
        """
        Verify report structure, ticker mention, and numeric grounding.

        Args:
            state: Completed pipeline state with report.

        Returns:
            Dict with section checks and passed flag.
        """
        report = state.get("report", "")
        ticker = state["ticker_meta"]["symbol"]
        required_sections = [
            "Executive Summary",
            "Fundamental Analysis",
            "Technical Analysis",
            "Sentiment Analysis",
            "Risk Assessment",
            "Final Recommendation",
        ]
        sections_present = all(section in report for section in required_sections)
        ticker_mentioned = ticker in report

        data = assemble_report_data(state)
        numbers_found = 0
        checks = [
            data.get("price"),
            state.get("fundamental", {}).get("pe_ratio"),
            state.get("technical", {}).get("rsi"),
            state.get("risk", {}).get("beta"),
            state.get("sentiment", {}).get("bullish_pct"),
        ]
        for val in checks:
            if val is not None and str(val) in report:
                numbers_found += 1

        passed = sections_present and ticker_mentioned and numbers_found >= 3
        return {
            "sections_present": sections_present,
            "ticker_mentioned": ticker_mentioned,
            "numbers_grounded": numbers_found,
            "passed": passed,
        }

    def run_full_eval(self, tickers: list[str]) -> dict:
        """
        Run all evaluation suites and print a summary table.

        Args:
            tickers: Tickers for fundamental evaluation.

        Returns:
            Combined results dict.
        """
        fund_results = self.evaluate_fundamental_agent(tickers)
        sentiment_samples = [
            {"text": "Company beats earnings expectations with strong revenue growth.", "label": "positive"},
            {"text": "Stock plunges after profit warning and layoff announcement.", "label": "negative"},
            {"text": "Markets closed unchanged amid low trading volume.", "label": "neutral"},
        ]
        sent_results = self.evaluate_sentiment_agent(sentiment_samples)

        report_state = self.orchestrator.run(tickers[0] if tickers else "AAPL", "Full eval")
        report_results = self.evaluate_report_agent(report_state)

        results = {
            "fundamental": fund_results,
            "sentiment": sent_results,
            "report": report_results,
        }

        print("\n" + "=" * 60)
        print("FINANCE AGENT EVALUATION SUMMARY")
        print("=" * 60)
        print(f"Fundamental Accuracy:  {fund_results['accuracy']:.2%}  (n={fund_results['n_samples']})")
        print(f"Sentiment Accuracy:    {sent_results['accuracy']:.2%}")
        print(f"Report Sections OK:    {report_results['sections_present']}")
        print(f"Report Ticker Found:   {report_results['ticker_mentioned']}")
        print(f"Report Numbers Found:  {report_results['numbers_grounded']}")
        print(f"Report Overall Pass:   {report_results['passed']}")
        print("=" * 60 + "\n")

        return results


if __name__ == "__main__":
    evaluator = Evaluator()
    evaluator.run_full_eval(["AAPL", "MSFT", "GOOGL"])
