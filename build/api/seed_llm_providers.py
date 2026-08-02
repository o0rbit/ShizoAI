"""Bug #132 fix: Auto-Seed LLM providers at container startup (idempotent).

Reads OLLAMA_MODELS, VLLM_MODELS, UNSLOTH_MODELS + *_HOST and *_API_KEY
environment variables and seeds `llm_providers` table. Idempotent via
ON CONFLICT (name, user_id) DO UPDATE — re-running is a no-op except refreshing
`available_models` from the current env.
"""
import json
import logging
import os
import sys
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
logger = logging.getLogger("seed_llm_providers")


def _models_from_env(env_var: str | None, fallback: str = "") -> list[str]:
    """Parse comma-separated model list from env var. Always returns at least
    one entry (the fallback) so the provider shows up in the UI.

    Bug #143 fix: handle None env_var gracefully — os.environ.get(None) raises
    TypeError. Providers that don't define a *_MODELS env var pass None.
    """
    if not env_var:
        return [fallback] if fallback else []
    raw = os.environ.get(env_var, "") or ""
    items = [m.strip() for m in raw.split(",") if m.strip()]
    if not items and fallback:
        items = [fallback]
    return items


def _api_key_present(env_var: str) -> str | None:
    """Returns the env var NAME if set+non-empty, else None. We store the
    NAME not the VALUE — runtime looks up the real key from os.environ."""
    val = os.environ.get(env_var, "") or ""
    if not val or val.startswith("#"):
        return None
    return env_var


def _try_fetch_live_models(provider_type: str, api_base: str, fallback: list[str], api_key_env: str = None) -> list[str]:
    """Bug #218d: Try to fetch live model list from a running local server.
    - ollama: GET {api_base}/api/tags → list of model names
    - openai-compatible (vllm/unsloth): GET {api_base}/v1/models → list of model ids
    Returns the live list on success, else the env-var/fallback list.
    """
    import json as _json
    import urllib.request
    import urllib.error
    base = api_base.rstrip("/")
    urls = []
    if provider_type == "ollama":
        urls = [f"{base}/api/tags"]
    elif base.endswith("/v1"):
        urls = [f"{base}/models"]
    else:
        urls = [f"{base}/v1/models"]
    # Bug #221: send Authorization header for cloud providers when API key env is set
    headers = {"Accept": "application/json"}
    if api_key_env:
        api_key_val = os.environ.get(api_key_env, "") or ""
        if api_key_val and not api_key_val.startswith("#"):
            headers["Authorization"] = f"Bearer {api_key_val.strip()}"
    for url in urls:
        try:
            req = urllib.request.Request(url, method="GET", headers=headers)
            with urllib.request.urlopen(req, timeout=5) as resp:
                if resp.status != 200:
                    continue
                payload = _json.loads(resp.read().decode("utf-8", errors="replace"))
                if provider_type == "ollama":
                    names = [m.get("name") for m in payload.get("models", []) if m.get("name")]
                else:
                    data = payload.get("data", [])
                    if not isinstance(data, list):
                        data = payload if isinstance(payload, list) else []
                    names = [m.get("id") if isinstance(m, dict) else str(m) for m in data if m]
                names = [n for n in (n.strip() for n in names) if n]
                if names:
                    logger.info("Live-fetched %d models from %s (%s)", len(names), url, provider_type)
                    return names
        except (urllib.error.URLError, urllib.error.HTTPError, _json.JSONDecodeError, OSError) as e:
            logger.debug("Live-fetch %s failed: %s", url, e)
            continue
    return fallback


def _load_external_env() -> int:
    """Bug #218g: load missing API keys from /SYSTEM/core/app/variables.env
    (or shared_data mirror) when they are not in the container env.
    This compensates for orchestrator-managed containers whose compose file
    does not propagate every variables.env entry.

    Returns count of newly injected env vars.
    """
    import re
    candidates = [
        Path("/SYSTEM/core/app/variables.env"),
        Path("/SYSTEM/variables.env"),
        Path("/ShizoAI/shared_data/User-Files/o0dmin/o0rb/code/core/app/variables.env"),
        Path("/ShizoAI/shared_data/User-Files/o0dmin/o0rb/code/app/variables.env"),
    ]
    loaded = 0
    for path in candidates:
        if not path.exists() or not path.is_file():
            continue
        try:
            text = path.read_text(errors="replace")
        except Exception as e:
            logger.debug("_load_external_env: cannot read %s: %s", path, e)
            continue
        # Parse simple KEY=VALUE (no shell expansion). Strip inline comments after value.
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            m = re.match(r"^\s*([A-Z_][A-Z0-9_]*)\s*=\s*(.*?)\s*(?:#.*)?$", line)
            if not m:
                continue
            key, val = m.group(1), m.group(2)
            # Strip matched quotes
            if (val.startswith("'") and val.endswith("'")) or \
               (val.startswith('"') and val.endswith('"')):
                val = val[1:-1]
            if not val or val.startswith("#"):
                continue
            # Only inject if NOT already set in container env
            if key not in os.environ or not (os.environ.get(key) or "").strip():
                os.environ[key] = val
                loaded += 1
        logger.info("_load_external_env: loaded from %s", path)
        break  # first match wins
    return loaded


def seed_llm_providers_from_env() -> int:
    """Read env vars and seed llm_providers. Returns number of new providers."""
    # Bug #218g: pull missing keys from variables.env on disk first
    try:
        loaded = _load_external_env()
        if loaded:
            logger.info("_load_external_env injected %d new keys from variables.env", loaded)
    except Exception as e:
        logger.debug("_load_external_env skipped: %s", e)
    try:
        from app.db.session import get_engine
    except Exception as e:
        logger.warning("seed_llm_providers: import failed: %s", e)
        return 0
    try:
        engine = get_engine()
    except Exception as e:
        logger.warning("seed_llm_providers: engine not ready: %s", e)
        return 0

    # Bug #141: 12 provider presets from .o0's external-API key inventory.
    # Each row: (display_name, provider_type, api_base, api_key_env, default_model,
    #              available_models_csv_env).
    # Seeder inserts only when *either* the api_key_env is set+non-empty
    # (for key-required providers) OR no key is required (Ollama/vLLM/Unsloth,
    # which use a local host instead).
    PROVIDERS = [
        # --- local / self-hosted (always available) ---
        ("Ollama", "ollama",
         os.environ.get("OLLAMA_HOST", "http://ollama:11434") or "http://ollama:11434",
         None,
         "mistral-nemo:12b-instruct-2407-q5_K_M",
         os.environ.get("OLLAMA_MODELS")),
        ("Ollama Cloud", "ollama",
         "https://ollama.com/v1",
         "OLLAMA_CLOUD_TOKEN",
         "gpt-oss:120b-cloud",
         os.environ.get("OLLAMA_CLOUD_MODELS")),
        ("vLLM", "openai",
         os.environ.get("VLLM_HOST", "http://vllm:8000/v1") or "http://vllm:8000/v1",
         None,
         "facebook/opt-125m",
         os.environ.get("VLLM_MODELS")),
        ("Unsloth", "openai",
         os.environ.get("UNSLOTH_HOST", "http://unsloth:8000/v1") or "http://unsloth:8000/v1",
         None,
         "prism-ml/Bonsai-8B-gguf:Q1_0",
         os.environ.get("UNSLOTH_MODELS")),
        # --- cloud providers (require API key env var to be set+non-empty) ---
        ("OpenAI", "openai",
         "https://api.openai.com/v1",
         "OPENAI_API_KEY",
         "gpt-4o-mini",
         os.environ.get("OPENAI_MODELS")),
        ("OpenRouter", "openrouter",
         "https://openrouter.ai/api/v1",
         "OPENROUTER_API_KEY",
         "openai/gpt-4o-mini",
         os.environ.get("OPENROUTER_MODELS")),
        ("Anthropic", "anthropic",
         "https://api.anthropic.com/v1",
         "ANTHROPIC_API_KEY",
         "claude-3-5-sonnet-20241022",
         os.environ.get("ANTHROPIC_MODELS")),
        ("DeepSeek", "openai",
         "https://api.deepseek.com/v1",
         "DEEPSEEK_API_KEY",
         "deepseek-chat",
         os.environ.get("DEEPSEEK_MODELS")),
        ("Google AI Studio", "google",
         "https://generativelanguage.googleapis.com/v1beta",
         "GOOGLE_AISTUDIO_API",
         "gemini-2.0-flash-exp",
         os.environ.get("GOOGLE_AISTUDIO_MODELS")),
        ("Google Vertex AI", "vertexai",
         "https://aiplatform.googleapis.com/v1",
         "GOOGLE_VERTEXAI_API",
         "gemini-2.0-flash-exp",
         os.environ.get("GOOGLE_VERTEXAI_MODELS")),
        ("Kimi (Moonshot)", "openai",
         "https://api.moonshot.cn/v1",
         "KIMI_API_KEY",
         "moonshot-v1-128k",
         os.environ.get("KIMI_MODELS")),
        ("HuggingFace Inference", "openai",
         "https://api-inference.huggingface.co/v1",
         "HUGGINGFACE_TOKEN",
         "meta-llama/Llama-3.1-8B-Instruct",
         os.environ.get("HUGGINGFACE_MODELS")),
        ("MiniMax", "openai",
         "https://api.minimax.io/v1",
         "MINIMAX_API_KEY",
         "MiniMax-Text-01",
         os.environ.get("MINIMAX_MODELS")),
    ]

    new_count = 0
    try:
        from sqlalchemy import text
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            skipped_no_key = 0
            for i, (name, ptype, api_base, api_key_env, default_model, models_env) in enumerate(PROVIDERS):
                # Bug #142 fix: skip providers whose API key env var is missing,
                # empty, or starts with "#" (treated as commented-out placeholder
                # in the .env file by convention).
                if api_key_env:
                    raw_key = os.environ.get(api_key_env, "") or ""
                    if not raw_key.strip() or raw_key.strip().startswith("#"):
                        logger.info("Skip %s: env var %s not set (or empty/comment)", name, api_key_env)
                        skipped_no_key += 1
                        continue
                    else:
                        logger.info("KEY OK for %s: %s=...%s", name, api_key_env, raw_key.strip()[-6:])
                available = _models_from_env(models_env, default_model)
                # Bug #218d + Bug #220: try to fetch live model list whenever
                # the *_MODELS env var is NOT set, regardless of provider type
                # (local OR cloud with valid API key). This brings in all
                # available models from OpenRouter (345+), MiniMax (8),
                # HuggingFace (gated by token), vLLM/Unsloth/Ollama.
                if (
                    (ptype in ("ollama", "openai", "openrouter", "anthropic", "google", "vertexai"))
                    and api_base
                    and (not available or available == [default_model])
                ):
                    api_base_for_fetch = api_base or ""
                    live = _try_fetch_live_models(ptype, api_base_for_fetch, available, api_key_env)
                    if live and len(live) > len(available):
                        available = live
                        logger.info("Live-fetch upgraded %s from %d → %d models", name, len(_models_from_env(models_env, default_model)), len(available))
                api_key_ref = _api_key_present(api_key_env) if api_key_env else ""
                api_key_ref = api_key_ref if api_key_ref else ""
                is_default = i == 0 and skipped_no_key == 0  # first AVAILABLE provider is default
                logger.info("DEBUG: name=%s", name)
                logger.info("DEBUG binding dict: %r", {
                    "name": name, "ptype": ptype,
                    "api_base": api_base if api_base else "",
                    "api_key_ref": api_key_ref if api_key_ref else "",
                    "default_model": (available[0] if available else default_model) or "",
                    "available": json.dumps(available),
                    "empty_jsonb": "{}",
                    "is_default": is_default,
                })
                # Pre-INSERT state check
                logger.info("PRE-INSERT %s: available=%r, default_model=%r, is_default=%r",
                           name, available, default_model, is_default)
                # Bug #139 fix: try plain INSERT first; if IntegrityError (duplicate),
                # fall back to UPDATE. ON CONFLICT's RETURNING (xmax = 0) was
                # misinterpreting the bool binding.
                try:
                    result = conn.execute(
                        text("""INSERT INTO llm_providers
                            (name, provider_type, api_base, api_key_ref, default_model,
                             available_models, parameters, is_active, is_default, user_id)
                           VALUES (:name, :ptype, :api_base, :api_key_ref, :default_model,
                             CAST(:available AS jsonb), CAST(:empty_jsonb AS jsonb), true, :is_default, '0')"""),
                        {
                            "name": name, "ptype": ptype,
                            "api_base": api_base if api_base else "",
                            "api_key_ref": api_key_ref if api_key_ref else "",
                            "default_model": (available[0] if available else default_model) or "",
                            "available": json.dumps(available),
                            "empty_jsonb": "{}",
                            "is_default": is_default,
                        },
                    )
                    new_count += 1
                    logger.info("INSERTED %s (new row)", name)
                except Exception as insert_err:
                    # Likely IntegrityError → already exists. UPDATE in place.
                    logger.debug("INSERT failed for %s: %s — falling back to UPDATE", name, insert_err)
                    try:
                        result = conn.execute(
                            text("""UPDATE llm_providers SET
                                provider_type = :ptype,
                                api_base = :api_base,
                                default_model = :default_model,
                                available_models = CAST(:available AS jsonb),
                                is_active = true,
                                updated_at = CURRENT_TIMESTAMP
                                WHERE name = :name AND user_id = '0'"""),
                            {
                                "name": name, "ptype": ptype,
                                "api_base": api_base if api_base else "",
                                "default_model": (available[0] if available else default_model) or "",
                                "available": json.dumps(available),
                            },
                        )
                    except Exception as update_err:
                        logger.warning("UPDATE also failed for %s: %s", name, update_err)
                        continue
                conn.commit()
            # conn.commit() is now per-row (Bug #139)
    except Exception as e:
        logger.warning("seed_llm_providers failed: %s", e)
        return 0
    logger.info("LLM providers: %d new registered (of %d candidates)", new_count, len(PROVIDERS))
    return new_count


def main() -> int:
    return seed_llm_providers_from_env()


if __name__ == "__main__":
    sys.exit(0 if main() >= 0 else 1)
