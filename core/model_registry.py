from __future__ import annotations

import os
from pathlib import Path

import mlflow
from core.config import get_settings


class ModelRegistry:
    def __init__(self, tracking_uri: str = "./mlflow") -> None:
        Path(tracking_uri).mkdir(parents=True, exist_ok=True)
        os.environ.setdefault("MLFLOW_ALLOW_FILE_STORE", "true")
        mlflow.set_tracking_uri(tracking_uri)
        mlflow.set_experiment("FinSight-AI")

    def log_run(
        self, job_id: str, ticker: str, model_versions: dict, metrics: dict
    ) -> str:
        with mlflow.start_run(run_name=job_id or ticker) as run:
            mlflow.set_tag("job_id", job_id)
            mlflow.set_tag("ticker", ticker)
            for name, version in model_versions.items():
                mlflow.set_tag(f"model.{name}", version)
            for key, value in metrics.items():
                try:
                    if value is not None:
                        mlflow.log_metric(key, float(value))
                except (TypeError, ValueError):
                    continue
            return run.info.run_id

    def get_model_versions(self) -> dict:
        settings = get_settings()
        paths = {
            "finbert_signal": settings.finbert_signal_path,
            "finbert_sentiment": settings.finbert_sentiment_path,
            "phi35_report": settings.phi35_report_path,
        }
        pretrained = {
            "finbert_signal": settings.hf_finbert_signal,
            "finbert_sentiment": settings.hf_finbert_sentiment,
            "phi35_report": settings.hf_phi35_report,
        }
        return {
            name: (
                f"finetuned:{os.path.abspath(path)}"
                if os.path.isdir(path)
                else f"pretrained:{pretrained[name]}"
            )
            for name, path in paths.items()
        }


registry = ModelRegistry()
