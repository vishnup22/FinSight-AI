"""Entrypoint for launching the Streamlit finance agents app."""

from __future__ import annotations

import subprocess
import sys


def main() -> int:
    """Start the Streamlit application."""
    return subprocess.call([sys.executable, "-m", "streamlit", "run", "app.py"])


if __name__ == "__main__":
    raise SystemExit(main())
