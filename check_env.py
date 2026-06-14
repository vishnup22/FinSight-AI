"""Verify FinSight-AI environment: Python, dependencies, and key files."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

REQUIRED_FILES = [
    "core/config.py",
    "orchestrator.py",
    "state.py",
    "backend/main.py",
    "backend/run.py",
    "requirements.txt",
    ".env.example",
]

REQUIRED_PACKAGES = [
    "fastapi",
    "uvicorn",
    "pydantic",
    "pydantic_settings",
    "pandas",
    "numpy",
    "yfinance",
    "httpx",
    "pytest",
]

OPTIONAL_PACKAGES = [
    "torch",
    "transformers",
    "chromadb",
]


def check_python() -> list[str]:
    errors: list[str] = []
    if sys.version_info < (3, 11):
        errors.append(f"Python 3.11+ required (found {sys.version.split()[0]})")
    return errors


def check_files() -> list[str]:
    errors: list[str] = []
    for rel in REQUIRED_FILES:
        if not (ROOT / rel).is_file():
            errors.append(f"Missing file: {rel}")
    return errors


def check_packages(required: list[str]) -> list[str]:
    errors: list[str] = []
    for name in required:
        try:
            importlib.import_module(name)
        except ImportError:
            errors.append(f"Missing package: {name} (run: pip install -r requirements.txt)")
    return errors


def check_env_file() -> list[str]:
    warnings: list[str] = []
    env_path = ROOT / ".env"
    if not env_path.is_file():
        warnings.append("No .env file — copy .env.example to .env and add NEWS_API_KEY")
        return warnings
    text = env_path.read_text(encoding="utf-8")
    if "NEWS_API_KEY=" in text and not _env_value(text, "NEWS_API_KEY"):
        warnings.append("NEWS_API_KEY is empty in .env (US news will be skipped)")
    return warnings


def _env_value(text: str, key: str) -> str:
    for line in text.splitlines():
        if line.startswith(f"{key}="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    errors.extend(check_python())
    errors.extend(check_files())
    errors.extend(check_packages(REQUIRED_PACKAGES))

    for name in OPTIONAL_PACKAGES:
        try:
            importlib.import_module(name)
        except ImportError:
            warnings.append(f"Optional package not installed: {name}")

    warnings.extend(check_env_file())

    print("FinSight-AI environment check")
    print("-" * 40)
    print(f"Python: {sys.version.split()[0]}")
    print(f"Root:   {ROOT}")

    if warnings:
        print("\nWarnings:")
        for msg in warnings:
            print(f"  ! {msg}")

    if errors:
        print("\nErrors:")
        for msg in errors:
            print(f"  x {msg}")
        print("\nFix errors above, then re-run: make check")
        return 1

    print("\nAll checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
