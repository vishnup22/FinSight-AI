from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "FinSight-AI"
    version: str = "1.0.0"
    environment: str = "development"
    debug: bool = False
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    db_url: str = "sqlite+aiosqlite:///./finsight.db"
    log_level: str = "INFO"
    news_api_key: str = ""
    hf_token: str = ""
    hf_finbert_signal: str = "ProsusAI/finbert"
    hf_finbert_sentiment: str = "ProsusAI/finbert"
    hf_phi35_report: str = "microsoft/Phi-3.5-mini-instruct"
    finbert_signal_path: str = "./models/finbert-signal"
    finbert_sentiment_path: str = "./models/finbert-sentiment"
    phi35_report_path: str = "./models/phi35-finance-report"

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()
