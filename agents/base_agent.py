from __future__ import annotations

import time
from abc import ABC, abstractmethod

from core.logger import get_logger


class BaseAgent(ABC):
    def __init__(self, name: str) -> None:
        self.name = name
        self.logger = get_logger(f"agent.{name}")

    @abstractmethod
    def run(self, state: dict) -> dict:
        ...

    def log(self, message: str, **kwargs) -> None:
        self.logger.info(message, extra=kwargs or None)

    def log_error(self, message: str, error: Exception, **kwargs) -> None:
        self.logger.error(f"{message}: {error}", extra=kwargs or None)

    def safe_run(self, state: dict) -> dict:
        start = time.monotonic()
        try:
            result = self.run(state)
            duration_ms = int((time.monotonic() - start) * 1000)
            self.log(f"completed in {duration_ms}ms")
            return result
        except Exception as exc:
            duration_ms = int((time.monotonic() - start) * 1000)
            self.log_error(f"failed after {duration_ms}ms", exc)
            state.setdefault("errors", []).append(f"{self.name}: {exc}")
            return state
