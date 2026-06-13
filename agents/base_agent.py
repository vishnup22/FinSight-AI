"""Abstract base class for all analysis agents."""

from __future__ import annotations

import time
import traceback
from abc import ABC, abstractmethod
from datetime import datetime


class BaseAgent(ABC):
    """Base agent with logging and safe execution wrapper."""

    def __init__(self, name: str) -> None:
        """
        Initialize agent with a display name.

        Args:
            name: Human-readable agent identifier used in logs.
        """
        self.name = name

    @abstractmethod
    def run(self, state: dict) -> dict:
        """
        Execute agent logic and return updated state.

        Args:
            state: Current pipeline state dict.

        Returns:
            Updated state dict.
        """

    def log(self, message: str) -> None:
        """
        Print a timestamped log line prefixed with the agent name.

        Args:
            message: Log message body.
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{self.name}] {timestamp} {message}")

    def safe_run(self, state: dict) -> dict:
        """
        Run the agent with error handling and timing.

        Args:
            state: Current pipeline state dict.

        Returns:
            Updated state dict; errors are appended on failure.
        """
        start = time.time()
        self.log("Starting")
        try:
            result = self.run(state)
            elapsed = time.time() - start
            self.log(f"Completed in {elapsed:.2f}s")
            return result
        except Exception as exc:
            elapsed = time.time() - start
            error_msg = f"{self.name} failed after {elapsed:.2f}s: {exc}"
            self.log(error_msg)
            traceback.print_exc()
            if "errors" not in state:
                state["errors"] = []
            state["errors"].append(error_msg)
            return state
