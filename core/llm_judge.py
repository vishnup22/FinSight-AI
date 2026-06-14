from __future__ import annotations

import json
import re
from statistics import mean

from core.model_loader import model_loader


class LLMJudge:
    METRICS = ("faithfulness", "completeness", "accuracy", "clarity", "actionability")

    def evaluate_report(self, report: str, state: dict) -> dict:
        try:
            prompt = (
                "<|system|>\nYou are a strict financial research QA judge. "
                "Return only valid JSON.<|end|>\n"
                "<|user|>\nScore this report from 1 to 10 on faithfulness, "
                "completeness, accuracy, clarity, and actionability. "
                "Use the provided analysis state as ground truth. "
                f"State: {json.dumps(self._compact_state(state), default=str)}\n"
                f"Report: {report}\n"
                'Return JSON like {"faithfulness":7,"completeness":7,"accuracy":7,"clarity":7,"actionability":7}.<|end|>\n'
                "<|assistant|>\n"
            )
            response = model_loader.generate(prompt)
            scores = self._parse_scores(response)
            overall = mean(float(scores[name]) for name in self.METRICS)
            scores["overall"] = round(overall, 2)
            scores["passed"] = overall >= 7.0
            return scores
        except Exception:
            return {"overall": 0, "passed": False}

    def _parse_scores(self, response: str) -> dict:
        match = re.search(r"\{.*\}", response or "", re.DOTALL)
        if not match:
            raise ValueError("judge response did not contain JSON")
        parsed = json.loads(match.group(0))
        scores = {}
        for name in self.METRICS:
            score = float(parsed[name])
            scores[name] = max(1.0, min(10.0, score))
        return scores

    def _compact_state(self, state: dict) -> dict:
        return {
            "ticker_meta": state.get("ticker_meta", {}),
            "fundamental": state.get("fundamental", {}),
            "technical": state.get("technical", {}),
            "sentiment": state.get("sentiment", {}),
            "risk": state.get("risk", {}),
            "rag_context": state.get("rag_context", {}),
        }


judge = LLMJudge()
