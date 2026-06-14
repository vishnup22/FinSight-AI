from __future__ import annotations

from core.model_loader import model_loader


class ModelExplainer:
    def __init__(self) -> None:
        self._explainer = None

    def explain_signal(self, text: str) -> dict:
        try:
            if model_loader.finbert_signal is None:
                return {"available": False}
            if self._explainer is None:
                from transformers_interpret import SequenceClassificationExplainer

                pipe = model_loader.finbert_signal
                self._explainer = SequenceClassificationExplainer(
                    pipe.model, pipe.tokenizer
                )
            attributions = self._explainer(text)
            ranked = sorted(
                attributions, key=lambda item: abs(float(item[1])), reverse=True
            )
            return {
                "available": True,
                "top_attributions": [
                    {
                        "word": word,
                        "score": round(float(score), 6),
                        "direction": "positive" if float(score) >= 0 else "negative",
                    }
                    for word, score in ranked[:5]
                ],
            }
        except Exception:
            return {"available": False}


explainer = ModelExplainer()
