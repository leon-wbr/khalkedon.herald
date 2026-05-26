"""Thin LLM client for generating Herald content.

Supports two modes:
- api:   OpenAI-compatible HTTP endpoint (Gemini, OpenAI, etc.)
- local: In-process inference via llama-cpp-python (GGUF models)
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

import httpx

log = logging.getLogger(__name__)

_PROMPTS_DIR = Path(__file__).resolve().parent.parent.parent / "prompts"
_TIMEOUT = float(os.environ.get("HERALD_LLM_TIMEOUT", "60"))

# Lazy-loaded llama_cpp model — kept alive for the process lifetime.
_local_model = None


def _get_config() -> tuple[str, str, str, str | None]:
    """Return (mode, base_url, model, api_key) from environment."""
    mode = os.environ.get("HERALD_LLM", "off").lower()
    base_url = os.environ.get("HERALD_LLM_BASE_URL", "")
    model = os.environ.get("HERALD_LLM_MODEL", "")
    api_key = os.environ.get("HERALD_LLM_API_KEY")
    return mode, base_url, model, api_key


def _get_local_model():
    """Load the GGUF model once, reuse on subsequent calls."""
    global _local_model
    if _local_model is not None:
        return _local_model

    from llama_cpp import Llama

    _, _, model_path, _ = _get_config()
    if not model_path:
        log.warning("HERALD_LLM=local but HERALD_LLM_MODEL not set")
        return None

    log.info("Loading local model: %s", model_path)
    _local_model = Llama(
        model_path=model_path,
        n_ctx=2048,
        n_threads=4,
        verbose=False,
    )
    return _local_model


def load_prompt(name: str, **kwargs: str) -> str:
    """Load a prompt template from prompts/<name>.txt and format it.

    The {lore} placeholder is automatically filled from prompts/lore.txt.
    """
    path = _PROMPTS_DIR / f"{name}.txt"
    template = path.read_text()
    lore = (_PROMPTS_DIR / "lore.txt").read_text()
    return template.format(lore=lore, **kwargs)


def _generate_api(system_prompt: str, user_prompt: str) -> str | None:
    """Generate via an OpenAI-compatible HTTP endpoint."""
    _, base_url, model, api_key = _get_config()

    if not base_url or not model:
        log.warning("HERALD_LLM=api but BASE_URL or MODEL not set")
        return None

    headers: dict[str, str] = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    url = f"{base_url.rstrip('/')}/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }

    resp = httpx.post(url, json=payload, headers=headers, timeout=_TIMEOUT)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]


def _generate_local(system_prompt: str, user_prompt: str) -> str | None:
    """Generate via in-process llama-cpp-python."""
    model = _get_local_model()
    if model is None:
        return None

    result = model.create_chat_completion(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=512,
    )
    return result["choices"][0]["message"]["content"]


def generate(system_prompt: str, user_prompt: str) -> str | None:
    """Generate text using the configured LLM backend.

    Returns the generated text, or None if disabled or on any error.
    """
    mode = _get_config()[0]

    if mode == "off":
        return None

    try:
        if mode == "api":
            return _generate_api(system_prompt, user_prompt)
        elif mode == "local":
            return _generate_local(system_prompt, user_prompt)
        else:
            log.warning("Unknown HERALD_LLM mode: %s", mode)
            return None
    except Exception:
        log.warning("LLM generation failed", exc_info=True)
        return None
