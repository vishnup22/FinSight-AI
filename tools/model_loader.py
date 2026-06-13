"""Model loading helpers with local-first and HuggingFace Hub fallback."""

from __future__ import annotations

import os

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline


def _device() -> int:
    """Return the Transformers pipeline device for the current machine."""
    return 0 if torch.cuda.is_available() else -1


def load_classifier(model_name: str, local_path: str, hf_repo: str):
    """Load a text classifier from local disk first, then HuggingFace Hub."""
    del model_name
    if os.path.isdir(local_path):
        return pipeline("text-classification", model=local_path, device=_device())
    try:
        return pipeline("text-classification", model=hf_repo, device=_device())
    except Exception:
        return None


def load_generator(local_path: str, hf_repo: str):
    """Load a text generator from local disk first, then HuggingFace Hub."""
    if os.path.isdir(local_path):
        model_path = local_path
    else:
        model_path = hf_repo
    try:
        tokenizer = AutoTokenizer.from_pretrained(model_path)
        model = AutoModelForCausalLM.from_pretrained(
            model_path,
            torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
        )
        return pipeline(
            "text-generation",
            model=model,
            tokenizer=tokenizer,
            device=_device(),
            max_new_tokens=600,
            do_sample=False,
        )
    except Exception:
        return None
