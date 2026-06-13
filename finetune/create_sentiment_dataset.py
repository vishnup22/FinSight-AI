"""Create a sentiment dataset from Financial PhraseBank."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from datasets import load_dataset

OUTPUT_PATH = Path("./data/sentiment_dataset.csv")
LABELS = {
    0: "negative",
    1: "neutral",
    2: "positive",
}


def _label_to_text(label: int | str) -> str:
    """Convert dataset label values to positive/negative/neutral text."""
    if isinstance(label, str):
        return label.lower()
    return LABELS[int(label)]


def main() -> None:
    """Load Financial PhraseBank and save text/label CSV."""
    raw = load_dataset("financial_phrasebank", "sentences_allagree")
    dataset = raw["train"]

    rows = [
        {
            "text": item["sentence"],
            "label": _label_to_text(item["label"]),
        }
        for item in dataset
    ]

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows, columns=["text", "label"])
    df.to_csv(OUTPUT_PATH, index=False)

    print(f"Saved {len(df)} rows to {OUTPUT_PATH}")
    print("\nClass distribution:")
    print(df["label"].value_counts().to_string())


if __name__ == "__main__":
    main()
