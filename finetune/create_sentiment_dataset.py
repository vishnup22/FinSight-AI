"""Create a sentiment dataset from Financial PhraseBank."""

from __future__ import annotations

from pathlib import Path
import zipfile

import pandas as pd
from huggingface_hub import hf_hub_download

OUTPUT_PATH = Path("./data/sentiment_dataset.csv")
DATASET_REPO = "takala/financial_phrasebank"
ZIP_PATH = "data/FinancialPhraseBank-v1.0.zip"
ALL_AGREE_FILE = "FinancialPhraseBank-v1.0/Sentences_AllAgree.txt"


def _load_all_agree_rows() -> list[dict[str, str]]:
    """Download and parse Financial PhraseBank all-agree examples."""
    zip_path = hf_hub_download(
        repo_id=DATASET_REPO,
        filename=ZIP_PATH,
        repo_type="dataset",
    )
    rows: list[dict[str, str]] = []
    with zipfile.ZipFile(zip_path) as archive:
        with archive.open(ALL_AGREE_FILE) as fh:
            for raw_line in fh:
                line = raw_line.decode("latin-1").strip()
                if not line or "@" not in line:
                    continue
                sentence, label = line.rsplit("@", 1)
                rows.append({"text": sentence.strip(), "label": label.strip().lower()})
    return rows


def main() -> None:
    """Load Financial PhraseBank and save text/label CSV."""
    rows = _load_all_agree_rows()

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows, columns=["text", "label"])
    df.to_csv(OUTPUT_PATH, index=False)

    print(f"Saved {len(df)} rows to {OUTPUT_PATH}")
    print("\nClass distribution:")
    print(df["label"].value_counts().to_string())


if __name__ == "__main__":
    main()
