# Run this notebook on Google Colab
# Runtime -> Change runtime type -> T4 GPU
# pip install unsloth transformers trl peft datasets bitsandbytes
# Phi-3.5 Mini - best quality for report generation
# Training time: ~2 hours on Colab T4
"""QLoRA fine-tuning of Phi-3.5 Mini for finance report generation."""

import json
import os
from pathlib import Path

from datasets import Dataset
from unsloth import FastLanguageModel
from trl import SFTConfig, SFTTrainer

DRIVE_PATH = "/content/drive/MyDrive/finance-agents/models/phi35-finance-report"
HF_USERNAME = os.getenv("HF_USERNAME", "your-hf-username")

MAX_SEQ_LENGTH = 1024
MODEL_NAME = "unsloth/Phi-3.5-mini-instruct"
DATA_PATH = Path("./data/report_dataset.json")
OUTPUT_DIR = "./models/phi35-finance-report"
HF_REPO = f"{HF_USERNAME}/phi35-finance-reporter"
TARGET_MODULES = [
    "q_proj",
    "k_proj",
    "v_proj",
    "o_proj",
    "gate_proj",
    "up_proj",
    "down_proj",
]


def mount_drive_if_available() -> None:
    """Mount Google Drive when running inside Colab."""
    try:
        from google.colab import drive

        drive.mount("/content/drive")
    except Exception as exc:
        print(f"Google Drive mount skipped: {exc}")


def format_chatml(example: dict) -> dict:
    """Format one instruction/input/output example as ChatML text."""
    text = (
        "<|im_start|>system\n"
        "You are a financial analyst.<|im_end|>\n"
        "<|im_start|>user\n"
        f"{example['instruction']}\n"
        f"{example['input']}<|im_end|>\n"
        "<|im_start|>assistant\n"
        f"{example['output']}<|im_end|>"
    )
    return {"text": text}


def main() -> None:
    """Fine-tune Phi with Unsloth, save to Drive, and push to Hub."""
    mount_drive_if_available()
    if HF_USERNAME == "your-hf-username":
        raise RuntimeError("Set HF_USERNAME before training, e.g. %env HF_USERNAME=pulipakav-1")

    with open(DATA_PATH, encoding="utf-8") as fh:
        raw_data = json.load(fh)

    dataset = Dataset.from_list(raw_data).map(format_chatml)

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
        args=SFTConfig(
            output_dir=OUTPUT_DIR,
            num_train_epochs=3,
            per_device_train_batch_size=4,
            gradient_accumulation_steps=4,
            learning_rate=2e-4,
            fp16=True,
            bf16=False,
            max_length=MAX_SEQ_LENGTH,
            dataset_text_field="text",
            report_to=[],
        ),
    )
    trainer.train()

    model.save_pretrained_merged(DRIVE_PATH, tokenizer, save_method="merged_16bit")
    tokenizer.save_pretrained(DRIVE_PATH)
    print(f"Merged model saved to {DRIVE_PATH}")

    model.push_to_hub_merged(HF_REPO, tokenizer)
    print(f"Merged model pushed to https://huggingface.co/{HF_REPO}")


if __name__ == "__main__":
    main()
