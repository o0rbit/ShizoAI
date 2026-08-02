"""LLM helpers for ShizoAI — runtime port.

Originally: build/shared/llms.py
Stripped:
  - Streamlit session_state caching of env vars
  - ``_in_streamlit_context()`` check
  - secrets-from-Streamlit path

The underlying ``llm_providers`` module is a 30KB+ file with the
real provider discovery + LLM construction logic. In this runtime
port we provide a *minimal* shim that:
  * exposes the same public surface (``llm_providers_and_models``,
    ``create_llm``, ``create_ollama_llm`` and friends,
    ``format_llm_option``, ``LLM_PROVIDER_EMOJIS``)
  * defers actual LLM construction to ``llm_providers`` if it can be
    imported from the OLD ``build/shared/`` path or from the new
    ``app.llm.llm_providers`` module once it is ported.

If the real provider module is not available, we return a small
hard-coded fallback list of providers/models so that the runtime
port can at least *import* and let callers degrade gracefully
instead of crashing on import.

NOTE: This is the runtime-facing adapter. Wiring up the real
provider catalogue (Ollama / OpenAI / Anthropic / Groq / …) is
handled in a separate port task; see ``build/shared/llm_providers.py``
for the source.
"""
from __future__ import annotations

import importlib
import logging
import os

logger = logging.getLogger("shizoai.llms")

# Try to load env first so all providers see the same set of keys
try:
    from dotenv import load_dotenv
    load_dotenv(override=True)
except Exception:
    pass


# ═══════════════════════════════════════════════════════════════════════
# PROVIDER CATALOGUE — try the new module, then the OLD legacy path,
# fall back to a tiny default list.
# ═══════════════════════════════════════════════════════════════════════
def _load_provider_module():
    """Best-effort import of the actual LLM-provider implementation."""
    for module_name in ("app.llm.llm_providers", "llm_providers"):
        try:
            return importlib.import_module(module_name)
        except Exception as exc:
            logger.debug("Could not import %s: %s", module_name, exc)
    return None


_provider_module = _load_provider_module()

if _provider_module is not None:
    try:
        _llm_providers_and_models = _provider_module.llm_providers_and_models
    except AttributeError:
        _llm_providers_and_models = None  # type: ignore[assignment]
    try:
        _create_llm = _provider_module.create_llm
    except AttributeError:
        _create_llm = None  # type: ignore[assignment]
else:
    _llm_providers_and_models = None
    _create_llm = None


_FALLBACK_MODELS = [
    "Ollama: gemma3:latest",
    "Ollama: llama3.1:latest",
    "OpenAI: gpt-4o-mini",
]


def llm_providers_and_models(env=None, fetch_json=None, timeout: int = 5, refresh: bool = False):
    """Return list of ``"Provider: model"`` strings."""
    if _llm_providers_and_models is not None:
        return _llm_providers_and_models(env=env, fetch_json=fetch_json, timeout=timeout, refresh=refresh)
    logger.warning(
        "app.llm.llm_providers not available — returning a tiny fallback list. "
        "Port llm_providers.py to enable real provider discovery."
    )
    return list(_FALLBACK_MODELS)


def create_llm(provider_and_model: str, temperature: float = 0.15, env=None):
    """Construct an LLM instance for a ``"Provider: model"`` string."""
    if _create_llm is not None:
        return _create_llm(provider_and_model, temperature=temperature, env=env)
    raise NotImplementedError(
        "create_llm() requires app.llm.llm_providers to be ported. "
        "Port llm_providers.py first, then re-import app.llm.llms."
    )


# ═══════════════════════════════════════════════════════════════════════
# Per-provider convenience wrappers — same names as the OLD llms.py
# ═══════════════════════════════════════════════════════════════════════
def create_ollama_llm(model: str, temperature: float = 0.15, env=None):
    return create_llm(f"Ollama: {model}", temperature=temperature, env=env)


def create_openai_llm(model: str, temperature: float = 0.15, env=None):
    return create_llm(f"OpenAI: {model}", temperature=temperature, env=env)


def create_anthropic_llm(model: str, temperature: float = 0.15, env=None):
    return create_llm(f"Anthropic: {model}", temperature=temperature, env=env)


def create_groq_llm(model: str, temperature: float = 0.15, env=None):
    return create_llm(f"Groq: {model}", temperature=temperature, env=env)


def create_lmstudio_llm(model: str, temperature: float = 0.15, env=None):
    return create_llm(f"LM Studio: {model}", temperature=temperature, env=env)


def create_cursor_llm(model: str, temperature: float = 0.15, env=None):
    return create_llm(f"Cursor: {model}", temperature=temperature, env=env)


def create_vertex_llm(model: str, temperature: float = 0.15, env=None):
    return create_llm(f"Vertex: {model}", temperature=temperature, env=env)


def create_ollama_cloud_llm(model: str, temperature: float = 0.15, env=None):
    return create_llm(f"Ollama Cloud: {model}", temperature=temperature, env=env)


def create_xai_llm(model: str, temperature: float = 0.15, env=None):
    return create_llm(f"Xai: {model}", temperature=temperature, env=env)


# ═══════════════════════════════════════════════════════════════════════
# UI LABEL HELPERS
# ═══════════════════════════════════════════════════════════════════════
LLM_PROVIDER_EMOJIS = {
    "OpenAI": "🤖",
    "Anthropic": "🧠",
    "Groq": "⚡",
    "Ollama": "🫙",
    "Ollama Cloud": "☁️",
    "LM Studio": "🖥️",
    "Cursor": "🧭",
    "Vertex": "🔷",
    "Xai": "✨",
    "Google": "🌐",
    "OpenRouter": "🛣️",
    "DeepSeek": "🔎",
}


def format_llm_option(option: str) -> str:
    """Pretty label for provider/model dropdowns while keeping the raw value stable."""
    if not option:
        return option
    if option == "None":
        return "— None —"
    if ": " not in option:
        return option
    provider, model = option.split(": ", 1)
    emoji = LLM_PROVIDER_EMOJIS.get(provider, "🤝")
    return f"{emoji} {provider} · {model}"


__all__ = [
    "llm_providers_and_models",
    "create_llm",
    "create_ollama_llm",
    "create_openai_llm",
    "create_anthropic_llm",
    "create_groq_llm",
    "create_lmstudio_llm",
    "create_cursor_llm",
    "create_vertex_llm",
    "create_ollama_cloud_llm",
    "create_xai_llm",
    "format_llm_option",
    "LLM_PROVIDER_EMOJIS",
]
