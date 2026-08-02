"""Pytest for LLM provider catalog discovery.

PORTED 2026-07-16 from shizoai-streamlit/build/shared/test_llm_providers.py.
Import rewritten from `from llm_providers import ...` to `from app.llm.llm_providers import ...`
because the React module lives at app/llm/llm_providers.py.

Run via:
    cd /workspace/user0/o0rb.code/addons/agent/shizoai-react/build/api
    pytest app/llm/test_llm_providers.py -v
"""
from app.llm.llm_providers import discover_llm_catalog, llm_providers_and_models


def test_discover_llm_catalog_discovers_local_external_and_special_models():
    env = {
        "OLLAMA_HOST": "http://ollama:11434",
        "VLLM_HOST": "http://vllm:8000",
        "UNSLOTH_HOST": "http://unsloth:8000",
        "OPENAI_API_KEY": "sk-openai",
        "CLAUDE_CODEX_API": "sk-claude",
        "GROQ_API_KEY": "sk-groq",
        "OPENROUTER_API_KEY": "***",
        "GOOGLE_AISTUDIO_API": "sk-google",
        "VERTEX_API_KEY": "sk-vertex",
        "CURSOR_API_KEY": "sk-cursor",
        "DEEPSEEK_API_KEY": "sk-deepseek",
    }

    def fetch_json(url, headers=None, timeout=5):
        if url == "http://ollama:11434/api/tags":
            return {"models": [{"name": "mistral-nemo:latest"}, {"name": "deepseek-v4-flash:cloud"}]}
        if url == "http://vllm:8000/v1/models":
            return {"data": [{"id": "Qwen2.5-7B-Instruct"}]}
        if url == "http://unsloth:8000/v1/models":
            return {"data": [{"id": "Bonsai-8B"}]}
        if url == "https://api.openai.com/v1/models":
            return {"data": [{"id": "gpt-4.1-mini"}]}
        if url == "https://api.anthropic.com/v1/models":
            return {"data": [{"id": "claude-3-7-sonnet-20250219"}]}
        if url == "https://api.groq.com/openai/v1/models":
            return {"data": [{"id": "llama-3.3-70b-versatile"}]}
        if url == "https://openrouter.ai/api/v1/models":
            return {"data": [{"id": "openai/gpt-4o-mini"}]}
        if url.startswith("https://generativelanguage.googleapis.com/v1beta/models"):
            return {"models": [{"name": "models/gemini-2.0-flash"}]}
        if url == "https://api.deepseek.com/v1/models":
            return {"data": [{"id": "deepseek-chat"}]}
        if url == "https://api.cursor.com/v1/models":
            return {"data": [{"id": "cursor-small"}]}
        raise AssertionError(f"unexpected url: {url}")

    catalog = discover_llm_catalog(env=env, fetch_json=fetch_json)

    assert catalog == {
        "Ollama": ["mistral-nemo:latest"],
        "Ollama Cloud": ["deepseek-v4-flash:cloud"],
        "vLLM": ["Qwen2.5-7B-Instruct"],
        "Unsloth": ["Bonsai-8B"],
        "OpenAI": ["gpt-4.1-mini"],
        "Anthropic": ["claude-3-7-sonnet-20250219"],
        "Groq": ["llama-3.3-70b-versatile"],
        "OpenRouter": ["openai/gpt-4o-mini"],
        "Google": ["gemini-2.0-flash"],
        "Vertex": ["gemini-2.0-flash"],
        "Cursor": ["cursor-small"],
        "DeepSeek": ["deepseek-chat"],
    }

    assert llm_providers_and_models(env=env, fetch_json=fetch_json) == [
        "Ollama: mistral-nemo:latest",
        "Ollama Cloud: deepseek-v4-flash:cloud",
        "vLLM: Qwen2.5-7B-Instruct",
        "Unsloth: Bonsai-8B",
        "OpenAI: gpt-4.1-mini",
        "Anthropic: claude-3-7-sonnet-20250219",
        "Groq: llama-3.3-70b-versatile",
        "OpenRouter: openai/gpt-4o-mini",
        "Google: gemini-2.0-flash",
        "Vertex: gemini-2.0-flash",
        "Cursor: cursor-small",
        "DeepSeek: deepseek-chat",
    ]
