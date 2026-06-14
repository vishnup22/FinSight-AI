# GOOGLE COLAB T4 GPU
# pip install transformers datasets scikit-learn accelerate
"""Fine-tune ProsusAI/finbert for BUY/HOLD/SELL signal classification."""

from __future__ import annotations

import time

import numpy as np
import pandas as pd
from datasets import Dataset
from google.colab import drive
from sklearn.metrics import accuracy_score, f1_score
from transformers import AutoModelForSequenceClassification, AutoTokenizer, Trainer, TrainingArguments

drive.mount("/content/drive")

MODEL_NAME = "ProsusAI/finbert"
DATA_PATH = "/content/drive/MyDrive/FinSight-AI/data/fundamental_dataset.csv"
SAVE_PATH = "/content/drive/MyDrive/FinSight-AI/models/finbert-signal"
HUB_REPO = "your-username/finsight-finbert-signal"

LABEL2ID = {"SELL": 0, "HOLD": 1, "BUY": 2}
ID2LABEL = {value: key for key, value in LABEL2ID.items()}


def compute_metrics(eval_pred) -> dict:
    logits, labels = eval_pred
    predictions = np.argmax(logits, axis=-1)
    return {
        "accuracy": accuracy_score(labels, predictions),
        "macro_f1": f1_score(labels, predictions, average="macro", zero_division=0),
    }


def main() -> None:
    start = time.time()
    df = pd.read_csv(DATA_PATH)
    df = df.dropna(subset=["text", "label"]).copy()
    df["labels"] = df["label"].map(LABEL2ID)
    dataset = Dataset.from_pandas(df[["text", "labels"]]).train_test_split(test_size=0.2, seed=42)

    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_NAME,
        num_labels=3,
        id2label=ID2LABEL,
        label2id=LABEL2ID,
        ignore_mismatched_sizes=True,
    )

    def tokenize(batch):
        return tokenizer(batch["text"], truncation=True, padding="max_length", max_length=128)

    tokenized = dataset.map(tokenize, batched=True, remove_columns=["text"])
    args = TrainingArguments(
        output_dir="/content/finbert-signal-checkpoints",
        per_device_train_batch_size=32,
        per_device_eval_batch_size=32,
        num_train_epochs=5,
        eval_strategy="epoch",
        save_strategy="best",
        load_best_model_at_end=True,
        metric_for_best_model="macro_f1",
        greater_is_better=True,
        fp16=True,
        report_to="none",
    )

    trainer = Trainer(
        model=model,
        args=args,
        train_dataset=tokenized["train"],
        eval_dataset=tokenized["test"],
        compute_metrics=compute_metrics,
    )
    trainer.train()
    metrics = trainer.evaluate()
    trainer.save_model(SAVE_PATH)
    tokenizer.save_pretrained(SAVE_PATH)
    model.push_to_hub(HUB_REPO)
    tokenizer.push_to_hub(HUB_REPO)

    elapsed = time.time() - start
    print(f"accuracy={metrics['eval_accuracy']:.4f}")
    print(f"f1={metrics['eval_macro_f1']:.4f}")
    print(f"time_seconds={elapsed:.1f}")


if __name__ == "__main__":
    main()
