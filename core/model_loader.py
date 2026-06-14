import os
from typing import Optional

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline

from core.config import get_settings
from core.logger import get_logger

logger = get_logger(__name__)


class ModelLoader:
    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self._pipeline_device = 0 if self.device == "cuda" else -1
        self.finbert_signal: Optional[object] = None
        self.finbert_sentiment: Optional[object] = None
        self.phi35_report: Optional[object] = None

    def load_all(self) -> dict:
        settings = get_settings()
        status = {"finbert_signal": False, "finbert_sentiment": False, "phi35_report": False}

        # finbert_signal
        try:
            local = settings.finbert_signal_path
            source = local if os.path.isdir(local) else settings.hf_finbert_signal
            self.finbert_signal = pipeline(
                "text-classification",
                model=source,
                device=self._pipeline_device,
            )
            status["finbert_signal"] = True
            logger.info(f"Loaded finbert_signal from {source}")
        except Exception as exc:
            logger.warning(f"finbert_signal load failed: {exc}")

        # finbert_sentiment
        try:
            local = settings.finbert_sentiment_path
            source = local if os.path.isdir(local) else settings.hf_finbert_sentiment
            self.finbert_sentiment = pipeline(
                "text-classification",
                model=source,
                device=self._pipeline_device,
            )
            status["finbert_sentiment"] = True
            logger.info(f"Loaded finbert_sentiment from {source}")
        except Exception as exc:
            logger.warning(f"finbert_sentiment load failed: {exc}")

        # phi35_report
        try:
            local = settings.phi35_report_path
            source = local if os.path.isdir(local) else settings.hf_phi35_report
            dtype = torch.float16 if self.device == "cuda" else torch.float32
            tokenizer = AutoTokenizer.from_pretrained(source)
            model = AutoModelForCausalLM.from_pretrained(source, torch_dtype=dtype)
            self.phi35_report = pipeline(
                "text-generation",
                model=model,
                tokenizer=tokenizer,
                device=self._pipeline_device,
                max_new_tokens=600,
                do_sample=False,
            )
            status["phi35_report"] = True
            logger.info(f"Loaded phi35_report from {source}")
        except Exception as exc:
            logger.warning(f"phi35_report load failed: {exc}")

        return status

    def classify(self, text: str, model_name: str) -> dict:
        pipe = (
            self.finbert_signal if model_name == "finbert_signal" else self.finbert_sentiment
        )
        if pipe is None:
            return {"label": "HOLD", "score": 0.5}
        try:
            result = pipe(text, truncation=True, max_length=512)[0]
            return {"label": result["label"], "score": float(result["score"])}
        except Exception as exc:
            logger.warning(f"classify({model_name}) failed: {exc}")
            return {"label": "HOLD", "score": 0.5}

    def generate(self, prompt: str) -> str:
        if self.phi35_report is None:
            return ""
        try:
            result = self.phi35_report(prompt)
            return result[0]["generated_text"]
        except Exception as exc:
            logger.warning(f"generate failed: {exc}")
            return ""

    def model_status(self) -> dict:
        return {
            "finbert_signal": self.finbert_signal is not None,
            "finbert_sentiment": self.finbert_sentiment is not None,
            "phi35_report": self.phi35_report is not None,
        }


model_loader = ModelLoader()
