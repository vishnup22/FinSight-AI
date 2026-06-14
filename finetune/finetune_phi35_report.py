# GOOGLE COLAB T4 GPU
# pip install unsloth trl datasets bitsandbytes
"""Fine-tune Phi-3.5 Mini with Unsloth for markdown financial reports."""

from __future__ import annotations

import json
import time

from datasets import Dataset
from google.colab import drive
from unsloth import FastLanguageModel
from trl import SFTTrainer, SFTConfig

drive.mount("/content/drive")

MODEL_NAME = "unsloth/Phi-3.5-mini-instruct"
DATA_PATH = "/content/drive/MyDrive/FinSight-AI/data/report_dataset.json"
SAVE_PATH = "/content/drive/MyDrive/FinSight-AI/models/phi35-finance-report"
HUB_REPO = "your-username/finsight-phi35-report"
MAX_SEQ_LENGTH = 1024
TARGET_MODULES = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]


def format_example(example: dict) -> dict:
    return {
        "text": (
            "<|system|>You are a professional financial analyst.<|end|>\n"
            f"<|user|>{example['instruction']}\n{example['input']}<|end|>\n"
            f"<|assistant|>{example['output']}<|end|>"
        )
    }


def main() -> None:
    start = time.time()
    with open(DATA_PATH, encoding="utf-8") as file:
        examples = json.load(file)
    dataset = Dataset.from_list(examples).map(format_example, remove_columns=["instruction", "input", "output"])

    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=MODEL_NAME,
        max_seq_length=MAX_SEQ_LENGTH,
        load_in_4bit=True,
    )
    model = FastLanguageModel.get_peft_model(
        model,
        r=16,
        lora_alpha=16,
        target_modules=TARGET_MODULES,
        lora_dropout=0,
        bias="none",
        use_gradient_checkpointing="unsloth",
    )

    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        train_dataset=dataset,
        dataset_text_field="text",
        max_seq_length=MAX_SEQ_LENGTH,
        args=SFTConfig(
            output_dir="/content/phi35-finance-report-checkpoints",
            per_device_train_batch_size=2,
            gradient_accumulation_steps=4,
            learning_rate=2e-4,
            fp16=True,
            num_train_epochs=3,
            logging_strategy="epoch",
            save_strategy="epoch",
            report_to="none",
        ),
    )
    trainer.train()

    for row in trainer.state.log_history:
        if "loss" in row and "epoch" in row:
            print(f"epoch={row['epoch']:.2f} loss={row['loss']:.4f}")

    model.save_pretrained_merged(SAVE_PATH, tokenizer, save_method="merged_16bit")
    model.push_to_hub_merged(HUB_REPO, tokenizer, save_method="merged_16bit")

    elapsed = time.time() - start
    final_loss = trainer.state.log_history[-1].get("train_loss", "N/A") if trainer.state.log_history else "N/A"
    print(f"final_loss={final_loss}")
    print(f"total_time_seconds={elapsed:.1f}")


if __name__ == "__main__":
    main()
