from __future__ import annotations

import os
from typing import Any

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline


def _device() -> int:
    return 0 if torch.cuda.is_available() else -1


def _is_configured_repo(repo: str) -> bool:
    return bool(repo and "your-hf-username" not in repo)


def load_classifier(model_name: str, local_path: str, hf_repo: str):
    if os.path.isdir(local_path):
        try:
            return pipeline("text-classification", model=local_path, device=_device())
        except Exception as exc:
            print(
                f"[model_loader] Failed to load local {model_name} from {local_path}: {exc}"
            )
    if not _is_configured_repo(hf_repo):
        print(
            f"[model_loader] No configured HuggingFace repo for {model_name}; using fallback."
        )
        return None
    try:
        return pipeline("text-classification", model=hf_repo, device=_device())
    except Exception as exc:
        print(
            f"[model_loader] Failed to load {model_name} from HuggingFace repo {hf_repo}: {exc}"
        )
        return None


def load_generator(local_path: str, hf_repo: str):
    if os.path.isdir(local_path):
        model_path = local_path
    else:
        if not _is_configured_repo(hf_repo):
            print(
                "[model_loader] No configured HuggingFace repo for report generator; using template fallback."
            )
            return None
        model_path = hf_repo
    try:
        tokenizer = AutoTokenizer.from_pretrained(model_path)
        kwargs: dict[str, Any] = {
            "torch_dtype": torch.float16 if torch.cuda.is_available() else torch.float32
        }
        if torch.cuda.is_available():
            kwargs["device_map"] = "auto"
        model = AutoModelForCausalLM.from_pretrained(model_path, **kwargs)
        device = None if torch.cuda.is_available() else -1
        pipeline_kwargs: dict[str, Any] = {}
        if device is not None:
            pipeline_kwargs["device"] = device
        return pipeline(
            "text-generation",
            model=model,
            tokenizer=tokenizer,
            max_new_tokens=600,
            do_sample=False,
            **pipeline_kwargs,
        )
    except Exception as exc:
        print(
            f"[model_loader] Failed to load report generator from {model_path}: {exc}"
        )
        return None
