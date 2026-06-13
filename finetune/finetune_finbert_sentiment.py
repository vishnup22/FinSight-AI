# Run this notebook on Google Colab
# Runtime -> Change runtime type -> T4 GPU
# pip install transformers datasets peft accelerate scikit-learn
# Training time: ~10 minutes on Colab T4
"""Fine-tune FinBERT for financial sentiment classification."""

from pathlib import Path

import numpy as np
import pandas as pd
from datasets import Dataset
from google.colab import drive
from sklearn.metrics import accuracy_score, f1_score
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    Trainer,
    TrainingArguments,
)

drive.mount("/content/drive")
DRIVE_PATH = "/content/drive/MyDrive/finance-agents/models/finbert-sentiment"

LABEL2ID = {"positive": 0, "negative": 1, "neutral": 2}
ID2LABEL = {v: k for k, v in LABEL2ID.items()}
DATA_PATH = Path("./data/sentiment_dataset.csv")
OUTPUT_DIR = Path("./models/finbert-sentiment")
HF_REPO = "your-hf-username/finbert-financial-sentiment"


def compute_metrics(eval_pred) -> dict:
    """Compute accuracy and macro F1 for the trainer."""
    logits, labels = eval_pred
    preds = np.argmax(logits, axis=-1)
    accuracy = accuracy_score(labels, preds)
    macro_f1 = f1_score(labels, preds, average="macro", zero_division=0)
    return {
        "accuracy": float(accuracy),
        "macro_f1": float(macro_f1),
    }


def main() -> None:
    """Load sentiment CSV, fine-tune FinBERT, save to Drive, and push to Hub."""
    df = pd.read_csv(DATA_PATH)
    df["label_id"] = df["label"].map(LABEL2ID)
    dataset = Dataset.from_pandas(df[["text", "label_id"]])

    tokenizer = AutoTokenizer.from_pretrained("ProsusAI/finbert")
    model = AutoModelForSequenceClassification.from_pretrained(
        "ProsusAI/finbert",
        num_labels=3,
        id2label=ID2LABEL,
        label2id=LABEL2ID,
        ignore_mismatched_sizes=True,
    )

    def tokenize(batch):
        return tokenizer(
            batch["text"],
            padding="max_length",
            truncation=True,
            max_length=128,
        )

    tokenized = dataset.map(tokenize, batched=True)
    split = tokenized.train_test_split(test_size=0.2, seed=42)
    split = split.rename_column("label_id", "labels")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    training_args = TrainingArguments(
        output_dir=str(OUTPUT_DIR),
        num_train_epochs=5,
        per_device_train_batch_size=32,
        per_device_eval_batch_size=32,
        eval_strategy="epoch",
        save_strategy="best",
        load_best_model_at_end=True,
        metric_for_best_model="accuracy",
        logging_steps=10,
        fp16=True,
        report_to="none",
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=split["train"],
        eval_dataset=split["test"],
        compute_metrics=compute_metrics,
    )
    trainer.train()

    eval_results = trainer.evaluate()
    print(f"Final test accuracy: {eval_results.get('eval_accuracy', 0):.4f}")

    model.save_pretrained(DRIVE_PATH)
    tokenizer.save_pretrained(DRIVE_PATH)
    print(f"Model saved to {DRIVE_PATH}")

    model.push_to_hub(HF_REPO)
    tokenizer.push_to_hub(HF_REPO)
    print(f"Model pushed to https://huggingface.co/{HF_REPO}")


if __name__ == "__main__":
    main()
