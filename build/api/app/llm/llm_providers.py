"""
LLM Provider Discovery + Factory for ShizoAI.

Provider discovery + per-provider LLM factory functions, including OAuth
token injection for OpenAI (ChatGPT/Codex) and Anthropic (Claude Pro/Max).

Ported from OLD shizoai (build/shared/llm_providers.py) — Phase 9 rebuild.

Differences vs. OLD:
  * No Streamlit (the original had none either)
  * OAuth resolver / adapter / anthropic-betas imports updated to `app.oauth.*`
    and wrapped in try/except (the oauth package is being ported in a follow-up
    phase; missing modules gracefully fall through to API-key flow, which is
    the original behaviour).
  * No sys.path hacks — uses proper package imports.
  * The module is 100% pure logic; no UI, no DB.
"""
from __future__ import annotations

import copy
import json
import os
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence

from crewai import LLM
from langchain_anthropic import ChatAnthropic
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI


JsonFetcher = Callable[[str, Optional[dict], int], Any]


# Hermes-near curated model lists. OpenAI OAuth uses ChatGPT/Codex backend,
# not the normal OpenAI API, so do not show old GPT-4/GPT-4o API models there.
CODEX_OAUTH_MODELS: Sequence[str] = (
    "gpt-5.5",
    "gpt-5.5-pro",
    "gpt-5.4",
    "gpt-5.4-mini",
    "gpt-5.3-codex",
)

OPENAI_API_FALLBACK_MODELS: Sequence[str] = (
    "gpt-5.1",
    "gpt-5.1-mini",
    "gpt-5.1-nano",
    "gpt-4.1-mini",
    "gpt-4o-mini",
    "gpt-4o",
)

# Anthropic OAuth tokens (Claude Pro / Max subscriptions) are NOT valid for the
# normal Anthropic API — they require the claude.ai OAuth traffic routing and
# the OAuth-only beta flags. We expose only the OAuth-eligible Claude models
# here so the UI doesn't let users pick a model that the token can't call.
ANTHROPIC_OAUTH_MODELS: Sequence[str] = (
    "claude-sonnet-4-6",
    "claude-sonnet-4-5",
    "claude-opus-4-7",
    "claude-haiku-4-5",
    "claude-3-7-sonnet-20250219",
    "claude-3-5-sonnet-20241022",
)

CURATED_OPENROUTER_MODELS: Sequence[str] = (
    "anthropic/claude-opus-4.8",
    "anthropic/claude-opus-4.8-fast",
    "anthropic/claude-sonnet-4.6",
    "anthropic/claude-haiku-4.5",
    "openai/gpt-5.5",
    "openai/gpt-5.5-pro",
    "openai/gpt-5.4-mini",
    "google/gemini-3-pro-preview",
    "google/gemini-3.1-pro-preview",
    "google/gemini-3.5-flash",
    "x-ai/grok-4.3",
    "deepseek/deepseek-v4-pro",
    "deepseek/deepseek-v4-flash",
    "qwen/qwen3.7-max",
    "qwen/qwen3.7-plus",
    "qwen/qwen3.6-35b-a3b",
    "moonshotai/kimi-k2.6",
    "minimax/minimax-m3",
    "z-ai/glm-5.1",
    "xiaomi/mimo-v2.5-pro",
    "tencent/hy3-preview",
    "stepfun/step-3.7-flash",
    "nvidia/nemotron-3-super-120b-a12b",
)


def _first_env(env: Mapping[str, str], *keys: str) -> str:
    for key in keys:
        value = (env.get(key) or "").strip()
        if value:
            return value
    return ""


def _split_models(raw: str) -> List[str]:
    return [item.strip() for item in raw.split(",") if item and item.strip()]


def _dedupe(items: Iterable[str]) -> List[str]:
    seen = set()
    out: List[str] = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            out.append(item)
    return out


def _normalize_model_name(name: str) -> str:
    name = (name or "").strip()
    if not name:
        return ""
    if name.startswith("models/"):
        return name[len("models/") :]
    if name.startswith("model/"):
        return name[len("model/") :]
    return name


def _extract_model_names(payload: Any) -> List[str]:
    if isinstance(payload, dict):
        items = payload.get("data")
        if items is None:
            items = payload.get("models")
        if items is None:
            items = payload.get("items")
        if items is None:
            items = []
    elif isinstance(payload, list):
        items = payload
    else:
        return []

    names: List[str] = []
    for item in items:
        if isinstance(item, str):
            name = item
        elif isinstance(item, dict):
            name = (
                item.get("id")
                or item.get("name")
                or item.get("model")
                or item.get("model_name")
                or item.get("slug")
                or ""
            )
        else:
            name = ""
        name = _normalize_model_name(name)
        if name:
            names.append(name)
    return _dedupe(names)


def fetch_json(url: str, headers: Optional[dict] = None, timeout: int = 5) -> Any:
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


@dataclass(frozen=True)
class ProviderDiscovery:
    name: str
    kind: str  # local | openai_compatible | anthropic | groq | google | special
    host_env: Sequence[str] = ()
    token_env: Sequence[str] = ()
    models_env: Sequence[str] = ()
    default_host: str = ""
    default_models: Sequence[str] = ()
    model_endpoint: str = ""
    auth_header: Optional[str] = None
    extra_headers: Mapping[str, str] = None  # type: ignore[assignment]
    url_builder: Optional[Callable[[Mapping[str, str]], Optional[str]]] = None
    model_filter: Optional[Callable[[str], bool]] = None
    create_llm: Optional[Callable[[str, float, Mapping[str, str]], LLM]] = None


def _openai_compatible_create(model_prefix: str, base_url: str, api_key_env: Sequence[str], api_key_default: str = ""):
    def _factory(model: str, temperature: float, env: Mapping[str, str]) -> LLM:
        api_key = _first_env(env, *api_key_env) or api_key_default
        if api_key_env:
            for key in api_key_env:
                if api_key:
                    os.environ[key] = api_key
                    break
        if base_url:
            os.environ["OPENAI_API_BASE"] = base_url.rstrip("/")
        if api_key and "OPENAI_API_KEY" not in os.environ:
            os.environ["OPENAI_API_KEY"] = api_key
        final_model = model if model.startswith(f"{model_prefix}/") else f"{model_prefix}/{model}"
        return LLM(model=final_model, temperature=temperature, base_url=base_url or None)

    return _factory


def _create_ollama(model: str, temperature: float, env: Mapping[str, str]) -> LLM:
    host = _first_env(env, "OLLAMA_HOST") or "http://ollama:11434"
    os.environ["OPENAI_API_KEY"] = "sk-ollama"
    os.environ["OPENAI_API_BASE"] = host
    final_model = model if model.startswith("ollama/") else f"ollama/{model}"
    return LLM(model=final_model, temperature=temperature, base_url=host)


def _create_ollama_cloud(model: str, temperature: float, env: Mapping[str, str]) -> LLM:
    return _create_ollama(model, temperature, env)


def _create_vllm(model: str, temperature: float, env: Mapping[str, str]) -> LLM:
    host = _first_env(env, "VLLM_HOST") or "http://vllm:8000"
    os.environ["OPENAI_API_KEY"] = "sk-vllm"
    os.environ["OPENAI_API_BASE"] = host
    return LLM(model=model, temperature=temperature, base_url=host)


def _create_unsloth(model: str, temperature: float, env: Mapping[str, str]) -> LLM:
    host = _first_env(env, "UNSLOTH_HOST") or "http://unsloth:8000"
    os.environ["OPENAI_API_KEY"] = "sk-unsloth"
    os.environ["OPENAI_API_BASE"] = host
    return LLM(model=model, temperature=temperature, base_url=host)


def _create_openai(model: str, temperature: float, env: Mapping[str, str]) -> LLM:
    api_key = _first_env(env, "OPENAI_API_KEY", "CHATGPT_OPENAI_API")
    base_url = _first_env(env, "OPENAI_API_BASE") or "https://api.openai.com/v1"
    if api_key:
        os.environ["OPENAI_API_KEY"] = api_key
    os.environ["OPENAI_API_BASE"] = base_url
    return ChatOpenAI(openai_api_key=api_key or "sk-openai", openai_api_base=base_url, temperature=temperature, max_tokens=4095)


def _create_openai_oauth(model: str, temperature: float, env: Mapping[str, str]) -> LLM:
    """Create OpenAI-compatible LLM, preferring ShizoAI OAuth if present.

    Important: OpenAI OAuth currently gives ChatGPT/Codex tokens, not normal
    OpenAI API keys. When an OAuth token is present, use the local Codex
    Responses adapter instead of `ChatOpenAI(openai_api_base=chatgpt.com/...)`.
    Falls back to regular API-key OpenAI when no OAuth token is available.
    """
    try:
        from app.oauth.oauth_resolver import resolve_oauth_credentials
        creds = resolve_oauth_credentials("openai")
        if creds and creds.get("access_token"):
            from app.oauth.codex_oauth_adapter import build_codex_oauth_chat_model
            selected_model = (model or "").strip()
            if selected_model not in CODEX_OAUTH_MODELS and "codex" not in selected_model.lower():
                selected_model = os.getenv("SHIZOAI_CODEX_OAUTH_MODEL", CODEX_OAUTH_MODELS[0])
            return build_codex_oauth_chat_model(
                model=selected_model,
                access_token=creds["access_token"],
                base_url=creds.get("api_base_url") or "https://chatgpt.com/backend-api/codex",
                timeout=float(os.getenv("SHIZOAI_CODEX_OAUTH_TIMEOUT", "180")),
            )
    except Exception:
        pass  # OAuth unavailable or adapter import failed — fall through to API key

    return _create_openai(model, temperature, env)


def _create_anthropic(model: str, temperature: float, env: Mapping[str, str]) -> LLM:
    api_key = _first_env(env, "ANTHROPIC_API_KEY", "CLAUDE_CODEX_API")
    if api_key:
        os.environ["ANTHROPIC_API_KEY"] = api_key
    return ChatAnthropic(anthropic_api_key=api_key or "sk-anthropic", model_name=model, temperature=temperature, max_tokens=4095)


def _create_anthropic_oauth(model: str, temperature: float, env: Mapping[str, str]) -> LLM:
    """Create Anthropic LLM, preferring ShizoAI OAuth Bearer token if present.

    Falls back to the regular API-key flow (``_create_anthropic``) when no
    valid OAuth token is stored. Mirrors the pattern used by
    ``_create_openai_oauth``.

    OAuth-token mechanics (mirror of Hermes ``anthropic_adapter.py``):
      * Bearer auth via ``Authorization: Bearer *** header.
      * ``ANTHROPIC_API_KEY`` is set to "" in env so the anthropic SDK's
        ``_api_key_auth`` produces an empty ``X-Api-Key: ""`` (harmless —
        the server prefers the Bearer header when both are present).
      * ``anthropic-beta`` header carries the OAuth-eligible beta flags
        (``OAUTH_BETAS`` from :mod:`oauth_anthropic`) — without ``oauth-2025-04-20``
        the Anthropic server rejects OAuth-token traffic.
      * ``User-Agent`` advertises the Claude CLI client string so the routing
        layer accepts the request.
    """
    creds: Optional[Dict[str, Any]] = None
    try:
        from app.oauth.oauth_resolver import resolve_oauth_credentials
        creds = resolve_oauth_credentials("anthropic")
    except Exception:
        # resolver missing / DB unreachable — treat as no OAuth token
        creds = None

    if creds and creds.get("access_token"):
        token = creds["access_token"]

        # Apply OAuth model whitelist (Hermes pattern): if the user picked
        # a non-OAuth-eligible model, fall back to the first allowed one.
        selected_model = (model or "").strip()
        if not selected_model or selected_model not in ANTHROPIC_OAUTH_MODELS:
            selected_model = ANTHROPIC_OAUTH_MODELS[0]

        # Save & restore env vars around ChatAnthropic construction so we
        # don't leak the OAuth token or the empty API key into the process.
        saved_auth_token = os.environ.get("ANTHROPIC_AUTH_TOKEN")
        saved_api_key = os.environ.get("ANTHROPIC_API_KEY")
        saved_api_base = os.environ.get("ANTHROPIC_API_BASE")
        try:
            # (a) Some anthropic SDK builds read ANTHROPIC_AUTH_TOKEN directly.
            os.environ["ANTHROPIC_AUTH_TOKEN"] = token
            # (b) Suppress X-Api-Key so the SDK doesn't emit a real-looking
            #     fallback header (empty string is still passed but harmless).
            os.environ["ANTHROPIC_API_KEY"] = ""
            # (c) Honor API base override if the OAuth token came from a
            #     custom endpoint (Hermes-style proxies etc.).
            api_base = creds.get("api_base_url") or ""
            if api_base:
                os.environ["ANTHROPIC_API_BASE"] = api_base.rstrip("/")

            # (d) Import OAUTH constants lazily to avoid a hard dep at module
            #     load time when oauth_anthropic is intentionally absent.
            from app.oauth.oauth_anthropic import OAUTH_BETAS, CLAUDE_CODE_USER_AGENT

            return ChatAnthropic(
                model_name=selected_model,
                temperature=temperature,
                max_tokens=4095,
                anthropic_api_key="",  # empty → X-Api-Key: "" (harmless)
                default_headers={
                    # Primary: OAuth Bearer auth.
                    "Authorization": f"Bearer {token}",
                    # Beta flags required by Anthropic's OAuth routing.
                    "anthropic-beta": ",".join(OAUTH_BETAS),
                    # Claude-CLI user agent so the routing layer accepts us.
                    "User-Agent": CLAUDE_CODE_USER_AGENT,
                },
            )
        finally:
            # Restore prior env state so this LLM factory is re-entrant.
            if saved_auth_token is None:
                os.environ.pop("ANTHROPIC_AUTH_TOKEN", None)
            else:
                os.environ["ANTHROPIC_AUTH_TOKEN"] = saved_auth_token
            if saved_api_key is None:
                os.environ.pop("ANTHROPIC_API_KEY", None)
            else:
                os.environ["ANTHROPIC_API_KEY"] = saved_api_key
            if saved_api_base is None:
                os.environ.pop("ANTHROPIC_API_BASE", None)
            else:
                os.environ["ANTHROPIC_API_BASE"] = saved_api_base

    # No OAuth token (or resolver failure) → fall back to the API-key flow.
    return _create_anthropic(model, temperature, env)


def _create_groq(model: str, temperature: float, env: Mapping[str, str]) -> LLM:
    api_key = _first_env(env, "GROQ_API_KEY")
    if api_key:
        os.environ["GROQ_API_KEY"] = api_key
    return ChatGroq(groq_api_key=api_key or "sk-groq", model_name=model, temperature=temperature, max_tokens=4095)


def _create_google(model: str, temperature: float, env: Mapping[str, str]) -> LLM:
    api_key = _first_env(env, "GOOGLE_AISTUDIO_API", "GOOGLE_API_KEY")
    if api_key:
        os.environ["GOOGLE_API_KEY"] = api_key
    final_model = model if model.startswith("gemini/") else f"gemini/{model}"
    return LLM(model=final_model, temperature=temperature)


def _create_openrouter(model: str, temperature: float, env: Mapping[str, str]) -> LLM:
    api_key = _first_env(env, "OPENROUTER_API_KEY")
    if api_key:
        os.environ["OPENROUTER_API_KEY"] = api_key
    final_model = model if model.startswith("openrouter/") else f"openrouter/{model}"
    return LLM(model=final_model, temperature=temperature)


def _create_deepseek(model: str, temperature: float, env: Mapping[str, str]) -> LLM:
    api_key = _first_env(env, "DEEPSEEK_API_KEY")
    if api_key:
        os.environ["DEEPSEEK_API_KEY"] = api_key
    final_model = model if model.startswith("deepseek/") else f"deepseek/{model}"
    return LLM(model=final_model, temperature=temperature)


def _create_minimax(model: str, temperature: float, env: Mapping[str, str]) -> LLM:
    """Bug #221-MINIMAX-MISSING: factory for MiniMax (MiniMax-M2.7 by default).

    MiniMax is OpenAI-compatible (api.minimax.io/v1). We DON'T prepend a
    "minimax/" vendor prefix because litellm has no such provider — the
    base_url alone tells litellm to route the call there. Use the model
    name as-is so litellm hands it straight to the OpenAI-compatible
    client pointed at base_url.
    """
    api_key = _first_env(env, "MINIMAX_API_KEY")
    base_url = "https://api.minimax.io/v1"
    if api_key:
        os.environ["MINIMAX_API_KEY"] = api_key
        os.environ["OPENAI_API_KEY"] = api_key
    os.environ["OPENAI_API_BASE"] = base_url
    # Strip a "minimax/" prefix if user picked it (legacy), keep bare model name
    bare_model = model[len("minimax/"):] if model.startswith("minimax/") else model
    return LLM(model=bare_model, temperature=temperature, base_url=base_url)


def _create_xai(model: str, temperature: float, env: Mapping[str, str]) -> LLM:
    api_key = _first_env(env, "XAI_API_KEY")
    base_url = "https://api.x.ai/v1"
    if api_key:
        os.environ["XAI_API_KEY"] = api_key
    os.environ["OPENAI_API_BASE"] = base_url
    final_model = model if model.startswith("xai/") else f"xai/{model}"
    return LLM(model=final_model, temperature=temperature, base_url=base_url)


def _create_lmstudio(model: str, temperature: float, env: Mapping[str, str]) -> LLM:
    base_url = _first_env(env, "LMSTUDIO_API_BASE")
    if not base_url:
        raise ValueError("LMSTUDIO_API_BASE is not set")
    os.environ["OPENAI_API_KEY"] = "lm-studio"
    os.environ["OPENAI_API_BASE"] = base_url
    return ChatOpenAI(openai_api_key="lm-studio", openai_api_base=base_url, temperature=temperature, max_tokens=4095)


def _create_cursor(model: str, temperature: float, env: Mapping[str, str]) -> LLM:
    base_url = _first_env(env, "CURSOR_API_BASE") or "https://api.cursor.com/v1"
    api_key = _first_env(env, "CURSOR_API_KEY")
    if api_key:
        os.environ["CURSOR_API_KEY"] = api_key
        os.environ["OPENAI_API_KEY"] = api_key
    os.environ["OPENAI_API_BASE"] = base_url
    final_model = model if model.startswith("cursor/") else f"cursor/{model}"
    return LLM(model=final_model, temperature=temperature, base_url=base_url)


def _create_vertex(model: str, temperature: float, env: Mapping[str, str]) -> LLM:
    base_url = _first_env(env, "VERTEX_API_BASE", "GOOGLE_VERTEX_API_BASE") or "https://generativelanguage.googleapis.com/v1beta"
    api_key = _first_env(env, "VERTEX_API_KEY", "GOOGLE_VERTEX_API_KEY", "VERTEX_TOKEN", "VERTEX_ACCESS_TOKEN")
    if api_key:
        os.environ["VERTEX_API_KEY"] = api_key
        os.environ["OPENAI_API_KEY"] = api_key
    os.environ["OPENAI_API_BASE"] = base_url
    final_model = model if model.startswith("vertex/") else f"vertex/{model}"
    return LLM(model=final_model, temperature=temperature, base_url=base_url)


PROVIDER_SPECS: List[ProviderDiscovery] = [
    ProviderDiscovery(
        name="Ollama",
        kind="local",
        host_env=("OLLAMA_HOST",),
        models_env=("OLLAMA_MODELS",),
        default_host="http://ollama:11434",
        model_endpoint="/api/tags",
        default_models=(),
        model_filter=lambda model: not model.endswith(":cloud"),
        create_llm=_create_ollama,
    ),
    ProviderDiscovery(
        name="Ollama Cloud",
        kind="local",
        host_env=("OLLAMA_HOST",),
        models_env=("OLLAMA_CLOUD_MODELS",),
        default_host="http://ollama:11434",
        model_endpoint="/api/tags",
        default_models=(),
        model_filter=lambda model: model.endswith(":cloud"),
        create_llm=_create_ollama_cloud,
    ),
    ProviderDiscovery(
        name="vLLM",
        kind="local",
        host_env=("VLLM_HOST",),
        models_env=("VLLM_MODELS",),
        default_host="http://vllm:8000",
        model_endpoint="/v1/models",
        create_llm=_create_vllm,
    ),
    ProviderDiscovery(
        name="Unsloth",
        kind="local",
        host_env=("UNSLOTH_HOST",),
        models_env=("UNSLOTH_MODELS",),
        default_host="http://unsloth:8000",
        model_endpoint="/v1/models",
        create_llm=_create_unsloth,
    ),
    ProviderDiscovery(
        name="OpenAI",
        kind="openai_compatible",
        token_env=("OPENAI_API_KEY", "CHATGPT_OPENAI_API"),
        models_env=("OPENAI_PROXY_MODELS", "OPENAI_MODELS"),
        default_host="https://api.openai.com/v1",
        model_endpoint="/models",
        default_models=OPENAI_API_FALLBACK_MODELS,
        auth_header="Authorization",
        create_llm=_create_openai_oauth,
    ),
    ProviderDiscovery(
        name="Anthropic",
        kind="anthropic",
        token_env=("ANTHROPIC_API_KEY", "CLAUDE_CODEX_API"),
        models_env=("ANTHROPIC_MODELS", "CLAUDE_MODELS"),
        default_host="https://api.anthropic.com/v1",
        model_endpoint="/models",
        default_models=("claude-3-5-sonnet-20240620", "claude-3-7-sonnet-20250219"),
        auth_header="x-api-key",
        extra_headers={"anthropic-version": "2023-06-01"},
        # OAuth-aware factory: picks Bearer auth when a Claude-Code OAuth token
        # is stored, falls back to the API-key flow otherwise.
        create_llm=_create_anthropic_oauth,
    ),
    ProviderDiscovery(
        name="Groq",
        kind="groq",
        token_env=("GROQ_API_KEY",),
        models_env=("GROQ_MODELS",),
        default_host="https://api.groq.com/openai/v1",
        model_endpoint="/models",
        default_models=("llama-3.3-70b-versatile", "llama-3.1-8b-instant", "mixtral-8x7b-32768"),
        auth_header="Authorization",
        create_llm=_create_groq,
    ),
    ProviderDiscovery(
        name="OpenRouter",
        kind="openai_compatible",
        token_env=("OPENROUTER_API_KEY",),
        models_env=("OPENROUTER_MODELS",),
        default_host="https://openrouter.ai/api/v1",
        model_endpoint="/models",
        default_models=("openai/gpt-4o-mini", "openai/gpt-4.1-mini", "anthropic/claude-3.7-sonnet"),
        auth_header="Authorization",
        create_llm=_create_openrouter,
    ),
    ProviderDiscovery(
        name="Cursor",
        kind="openai_compatible",
        token_env=("CURSOR_API_KEY",),
        models_env=("CURSOR_MODELS",),
        default_host="https://api.cursor.com/v1",
        model_endpoint="/models",
        default_models=(),
        auth_header="Authorization",
        create_llm=_create_cursor,
        url_builder=lambda env: (
            f"{_first_env(env, 'CURSOR_API_BASE').rstrip('/')}/models"
            if _first_env(env, 'CURSOR_API_BASE')
            else "https://api.cursor.com/v1/models"
        ),
    ),
    ProviderDiscovery(
        name="Google",
        kind="google",
        token_env=("GOOGLE_AISTUDIO_API", "GOOGLE_API_KEY"),
        models_env=("GOOGLE_MODELS",),
        default_host="https://generativelanguage.googleapis.com/v1beta",
        model_endpoint="/models",
        default_models=("gemini-2.0-flash", "gemini-2.0-flash-lite", "gemini-1.5-pro"),
        create_llm=_create_google,
        url_builder=lambda env: (
            f"https://generativelanguage.googleapis.com/v1beta/models?key={urllib.parse.quote_plus(_first_env(env, 'GOOGLE_AISTUDIO_API', 'GOOGLE_API_KEY'))}"
            if _first_env(env, 'GOOGLE_AISTUDIO_API', 'GOOGLE_API_KEY')
            else None
        ),
    ),
    ProviderDiscovery(
        name="Vertex",
        kind="openai_compatible",
        token_env=("VERTEX_API_KEY", "GOOGLE_VERTEX_API_KEY", "VERTEX_TOKEN", "VERTEX_ACCESS_TOKEN"),
        models_env=("VERTEX_MODELS", "GOOGLE_VERTEX_MODELS"),
        default_host="https://generativelanguage.googleapis.com/v1beta",
        model_endpoint="/models",
        default_models=("gemini-2.0-flash", "gemini-2.0-flash-lite", "gemini-1.5-pro"),
        auth_header="Authorization",
        create_llm=_create_vertex,
        url_builder=lambda env: (
            f"{_first_env(env, 'VERTEX_API_BASE', 'GOOGLE_VERTEX_API_BASE').rstrip('/')}/models"
            if _first_env(env, 'VERTEX_API_BASE', 'GOOGLE_VERTEX_API_BASE')
            else (
                f"https://generativelanguage.googleapis.com/v1beta/models?key={urllib.parse.quote_plus(_first_env(env, 'VERTEX_API_KEY', 'GOOGLE_VERTEX_API_KEY', 'VERTEX_TOKEN', 'VERTEX_ACCESS_TOKEN'))}"
                if _first_env(env, 'VERTEX_API_KEY', 'GOOGLE_VERTEX_API_KEY', 'VERTEX_TOKEN', 'VERTEX_ACCESS_TOKEN')
                else None
            )
        ),
    ),
    ProviderDiscovery(
        name="DeepSeek",
        kind="openai_compatible",
        token_env=("DEEPSEEK_API_KEY",),
        models_env=("DEEPSEEK_MODELS",),
        default_host="https://api.deepseek.com/v1",
        model_endpoint="/models",
        default_models=("deepseek-chat", "deepseek-reasoner"),
        auth_header="Authorization",
        create_llm=_create_deepseek,
    ),
    ProviderDiscovery(
        # MiniMax (Bug #221-MINIMAX-MISSING): add to PROVIDER_SPECS so the
        # /api/llm_providers/provider-schema endpoint surfaces MiniMax, and the
        # LLM page UI shows it as a creatable provider. OpenAI-compatible with
        # Bearer auth. The 8 models M2/M2.1/M2.5/M2.7/M3 (+highspeed variants)
        # are returned by /v1/models live-fetch.
        name="MiniMax",
        kind="openai_compatible",
        token_env=("MINIMAX_API_KEY",),
        models_env=("MINIMAX_MODELS",),
        default_host="https://api.minimax.io/v1",
        model_endpoint="/models",
        default_models=(
            "MiniMax-M3",
            "MiniMax-M2.7",
            "MiniMax-M2.7-highspeed",
            "MiniMax-M2.5",
            "MiniMax-M2.5-highspeed",
            "MiniMax-M2.1",
            "MiniMax-M2.1-highspeed",
            "MiniMax-M2",
        ),
        auth_header="Authorization",
        create_llm=_create_minimax,
    ),
    ProviderDiscovery(
        name="Xai",
        kind="openai_compatible",
        token_env=("XAI_API_KEY",),
        models_env=("XAI_MODELS",),
        default_host="https://api.x.ai/v1",
        model_endpoint="/models",
        default_models=("xai/grok-2-1212", "xai/grok-beta"),
        auth_header="Authorization",
        create_llm=_create_xai,
    ),
    ProviderDiscovery(
        name="LM Studio",
        kind="openai_compatible",
        host_env=("LMSTUDIO_API_BASE",),
        models_env=("LMSTUDIO_MODELS",),
        default_host="http://lmstudio:1234/v1",
        model_endpoint="/models",
        default_models=("lms-default",),
        create_llm=_create_lmstudio,
    ),
]


_DISCOVERY_CACHE: Dict[tuple, Dict[str, List[str]]] = {}


def _provider_signature(env: Mapping[str, str], fetch_json_func: JsonFetcher) -> tuple:
    relevant_keys = [
        "OLLAMA_HOST",
        "OLLAMA_MODELS",
        "VLLM_HOST",
        "VLLM_MODELS",
        "UNSLOTH_HOST",
        "UNSLOTH_MODELS",
        "OPENAI_API_KEY",
        "CHATGPT_OPENAI_API",
        "OPENAI_API_BASE",
        "OPENAI_PROXY_MODELS",
        "OPENAI_MODELS",
        "ANTHROPIC_API_KEY",
        "CLAUDE_CODEX_API",
        "ANTHROPIC_MODELS",
        "CLAUDE_MODELS",
        "GROQ_API_KEY",
        "GROQ_MODELS",
        "OPENROUTER_API_KEY",
        "OPENROUTER_MODELS",
        "GOOGLE_AISTUDIO_API",
        "GOOGLE_API_KEY",
        "GOOGLE_MODELS",
        "VERTEX_API_KEY",
        "GOOGLE_VERTEX_API_KEY",
        "VERTEX_TOKEN",
        "VERTEX_ACCESS_TOKEN",
        "VERTEX_API_BASE",
        "GOOGLE_VERTEX_API_BASE",
        "VERTEX_MODELS",
        "GOOGLE_VERTEX_MODELS",
        "DEEPSEEK_API_KEY",
        "DEEPSEEK_MODELS",
        "XAI_API_KEY",
        "XAI_MODELS",
        "LMSTUDIO_API_BASE",
        "LMSTUDIO_MODELS",
        "CURSOR_API_KEY",
        "CURSOR_API_BASE",
        "CURSOR_MODELS",
        "OLLAMA_CLOUD_MODELS",
        "MINIMAX_API_KEY",
        "MINIMAX_MODELS",
    ]
    return (
        id(fetch_json_func),
        tuple((key, env.get(key, "")) for key in relevant_keys),
    )


def _oauth_token_valid(provider_id: str) -> bool:
    """Best-effort OAuth token check without making llm_providers depend hard on OAuth modules."""
    try:
        from app.oauth.oauth_store import is_token_valid
        return bool(is_token_valid(provider_id))
    except Exception:
        return False


def _env_override_models(env: Mapping[str, str], keys: Sequence[str]) -> List[str]:
    return _dedupe(_split_models(_first_env(env, *keys))) if keys else []


def _discover_provider_models(spec: ProviderDiscovery, env: Mapping[str, str], fetch_json_func: JsonFetcher, timeout: int) -> List[str]:
    models: List[str] = []

    # OpenAI OAuth is ChatGPT/Codex, not the normal OpenAI /v1 API. Do not
    # query /v1/models with the Codex token and do not show normal GPT-4o API
    # fallbacks; show a Hermes-near curated Codex list unless explicitly
    # overridden by OPENAI_CODEX_MODELS / SHIZOAI_CODEX_MODELS.
    if spec.name == "OpenAI" and _oauth_token_valid("openai"):
        override = _env_override_models(env, ("OPENAI_CODEX_MODELS", "SHIZOAI_CODEX_MODELS"))
        return override or list(CODEX_OAUTH_MODELS)

    # 1) Preferred: live API discovery if the provider is enabled.
    enabled = False
    if spec.host_env:
        host = _first_env(env, *spec.host_env) or spec.default_host
        enabled = bool(host)
    elif spec.token_env:
        enabled = bool(_first_env(env, *spec.token_env))
        host = spec.default_host
    else:
        host = spec.default_host

    if not enabled:
        return _dedupe(list(_split_models(_first_env(env, *spec.models_env))) if spec.models_env else [])

    endpoint_url: Optional[str]
    if spec.url_builder is not None:
        endpoint_url = spec.url_builder(env)
    else:
        endpoint_url = None
        if host:
            endpoint_url = f"{host.rstrip('/')}{spec.model_endpoint}"

    if endpoint_url:
        headers = {}
        if spec.auth_header:
            token = _first_env(env, *spec.token_env)
            if token:
                if spec.auth_header.lower() == "authorization":
                    headers["Authorization"] = f"Bearer {token}"
                else:
                    headers[spec.auth_header] = token
        if spec.extra_headers:
            headers.update(dict(spec.extra_headers))

        try:
            payload = fetch_json_func(endpoint_url, headers or None, timeout)
            models = _extract_model_names(payload)
        except Exception:
            models = []

    if models and spec.model_filter is not None:
        models = [model for model in models if spec.model_filter(model)]

    # OpenRouter's raw /models endpoint returns hundreds of entries. Hermes
    # intentionally shows a curated catalog. Default ShizoAI to the same UX,
    # but allow raw mode via SHIZOAI_OPENROUTER_RAW_MODELS=1.
    if spec.name == "OpenRouter" and models and env.get("SHIZOAI_OPENROUTER_RAW_MODELS", "0") != "1":
        live = set(models)
        curated_live = [model for model in CURATED_OPENROUTER_MODELS if model in live]
        if curated_live:
            models = curated_live

    if not models and spec.models_env:
        models = _dedupe(_split_models(_first_env(env, *spec.models_env)))
        if spec.model_filter is not None:
            models = [model for model in models if spec.model_filter(model)]

    if not models and spec.default_models:
        models = list(spec.default_models)
        if spec.model_filter is not None:
            models = [model for model in models if spec.model_filter(model)]

    return _dedupe(models)


def discover_llm_catalog(
    env: Optional[Mapping[str, str]] = None,
    fetch_json: Optional[JsonFetcher] = None,
    timeout: int = 5,
    refresh: bool = False,
) -> Dict[str, List[str]]:
    env = env or os.environ
    fetch_json_func = fetch_json or globals()["fetch_json"]
    signature = _provider_signature(env, fetch_json_func)

    if not refresh and signature in _DISCOVERY_CACHE:
        return copy.deepcopy(_DISCOVERY_CACHE[signature])

    catalog: Dict[str, List[str]] = {}
    for spec in PROVIDER_SPECS:
        models = _discover_provider_models(spec, env, fetch_json_func, timeout)
        if models:
            catalog[spec.name] = models

    _DISCOVERY_CACHE[signature] = copy.deepcopy(catalog)
    return catalog


def llm_providers_and_models(
    env: Optional[Mapping[str, str]] = None,
    fetch_json: Optional[JsonFetcher] = None,
    timeout: int = 5,
    refresh: bool = False,
) -> List[str]:
    catalog = discover_llm_catalog(env=env, fetch_json=fetch_json, timeout=timeout, refresh=refresh)
    return [f"{provider}: {model}" for provider, models in catalog.items() for model in models]


def create_llm(provider_and_model: str, temperature: float = 0.15, env: Optional[Mapping[str, str]] = None) -> LLM:
    env = env or os.environ
    if ": " not in provider_and_model:
        raise ValueError("Input string must be in format 'Provider: Model'")

    provider, model = provider_and_model.split(": ", 1)
    spec = next((item for item in PROVIDER_SPECS if item.name == provider), None)
    if spec is None or spec.create_llm is None:
        raise ValueError(f"LLM provider {provider} is not recognized or not supported")

    return spec.create_llm(model, temperature, env)
