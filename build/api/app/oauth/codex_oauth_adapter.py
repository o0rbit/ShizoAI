"""
LangChain-compatible ChatModel adapter for OpenAI ChatGPT/Codex OAuth tokens.

Why this exists:
- OpenAI/ChatGPT OAuth via Hermes/Codex DeviceAuth returns tokens for
  `https://chatgpt.com/backend-api/codex`, not normal `https://api.openai.com/v1`.
- CrewAI/LangChain expect a ChatModel-like object.
- This adapter exposes a small BaseChatModel implementation and translates
  LangChain chat messages into Codex Responses API requests.

The key wire details are ported from Hermes Agent:
- `originator: codex_cli_rs`
- `User-Agent: codex_cli_rs/0.0.0 (...)`
- optional `ChatGPT-Account-ID` extracted from the OAuth JWT claim
  `https://api.openai.com/auth.chatgpt_account_id`
- streaming `POST /responses` and event-driven text assembly
"""

from __future__ import annotations

import base64
import json
import time
from typing import Any, Dict, Iterable, List, Optional, Tuple

import httpx
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field


DEFAULT_CODEX_BASE_URL = "https://chatgpt.com/backend-api/codex"


def codex_cloudflare_headers(access_token: str) -> Dict[str, str]:
    """Return headers required by ChatGPT/Codex backend.

    Mirrors Hermes Agent's `_codex_cloudflare_headers()`.
    """
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
        "Accept": "text/event-stream, application/json",
        "User-Agent": "codex_cli_rs/0.0.0 (ShizoAI Studio)",
        "originator": "codex_cli_rs",
    }
    if not isinstance(access_token, str) or not access_token.strip():
        return headers
    try:
        parts = access_token.split(".")
        if len(parts) < 2:
            return headers
        payload_b64 = parts[1] + "=" * (-len(parts[1]) % 4)
        claims = json.loads(base64.urlsafe_b64decode(payload_b64))
        acct_id = claims.get("https://api.openai.com/auth", {}).get("chatgpt_account_id")
        if isinstance(acct_id, str) and acct_id:
            headers["ChatGPT-Account-ID"] = acct_id
    except Exception:
        pass
    return headers


def _message_text(message: BaseMessage) -> str:
    content = message.content
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: List[str] = []
        for item in content:
            if isinstance(item, dict):
                if item.get("type") in {"text", "input_text"}:
                    parts.append(str(item.get("text", "")))
                elif "text" in item:
                    parts.append(str(item.get("text", "")))
            elif item is not None:
                parts.append(str(item))
        return "\n".join([p for p in parts if p])
    return str(content or "")


def _convert_messages(messages: List[BaseMessage]) -> Tuple[str, List[Dict[str, Any]]]:
    """Convert LangChain messages into Codex Responses `instructions` + `input`."""
    instructions: List[str] = []
    input_msgs: List[Dict[str, Any]] = []

    for msg in messages:
        text = _message_text(msg)
        if isinstance(msg, SystemMessage):
            if text:
                instructions.append(text)
            continue
        if isinstance(msg, HumanMessage):
            role = "user"
        elif isinstance(msg, AIMessage):
            role = "assistant"
        elif isinstance(msg, ToolMessage):
            # Codex Responses API accepts function/tool feedback differently;
            # keep it as user-visible context for CrewAI's common text path.
            role = "user"
            text = f"Tool result ({getattr(msg, 'tool_call_id', '')}):\n{text}"
        else:
            role = getattr(msg, "type", "user") or "user"
            if role not in {"user", "assistant", "developer"}:
                role = "user"
        input_msgs.append({"role": role, "content": text})

    return "\n\n".join(instructions).strip() or "You are a helpful assistant.", input_msgs or [{"role": "user", "content": ""}]


def _convert_tools(tools: Any) -> List[Dict[str, Any]]:
    """Convert OpenAI/LangChain function tools into Responses function tools."""
    converted: List[Dict[str, Any]] = []
    if not tools:
        return converted
    for tool in tools:
        if not isinstance(tool, dict):
            continue
        if tool.get("type") == "function" and isinstance(tool.get("function"), dict):
            fn = tool["function"]
            name = fn.get("name")
            if name:
                converted.append({
                    "type": "function",
                    "name": name,
                    "description": fn.get("description", ""),
                    "parameters": fn.get("parameters", {}),
                })
        elif tool.get("name"):
            converted.append({
                "type": "function",
                "name": tool.get("name"),
                "description": tool.get("description", ""),
                "parameters": tool.get("parameters", tool.get("args_schema", {})),
            })
    return converted


def _parse_sse_lines(lines: Iterable[str]) -> Iterable[Dict[str, Any]]:
    """Yield JSON events from an SSE response line iterator."""
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith(":"):
            continue
        if not line.startswith("data:"):
            continue
        data = line[len("data:"):].strip()
        if not data or data == "[DONE]":
            continue
        try:
            yield json.loads(data)
        except Exception:
            continue


def _event_get(event: Any, key: str, default: Any = None) -> Any:
    if isinstance(event, dict):
        return event.get(key, default)
    return getattr(event, key, default)


class ChatCodexOAuth(BaseChatModel):
    """Minimal LangChain ChatModel for ChatGPT/Codex OAuth tokens."""

    model_name: str = Field(default="gpt-5-codex")
    access_token: str = Field(default="")
    base_url: str = Field(default=DEFAULT_CODEX_BASE_URL)
    timeout: float = Field(default=180.0)

    @property
    def _llm_type(self) -> str:
        return "shizoai-codex-oauth"

    @property
    def _identifying_params(self) -> Dict[str, Any]:
        return {"model_name": self.model_name, "base_url": self.base_url}

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        instructions, input_msgs = _convert_messages(messages)
        model = kwargs.get("model") or self.model_name

        payload: Dict[str, Any] = {
            "model": model,
            "instructions": instructions,
            "input": input_msgs,
            "store": False,
            "stream": True,
        }

        # Codex backend rejects normal OpenAI chat-completion sampling fields.
        # Intentionally omit temperature/max_tokens unless Codex supports them.
        tools = _convert_tools(kwargs.get("tools"))
        if tools:
            payload["tools"] = tools

        extra_body = kwargs.get("extra_body") or {}
        if isinstance(extra_body, dict):
            reasoning_cfg = extra_body.get("reasoning")
            if isinstance(reasoning_cfg, dict) and reasoning_cfg.get("enabled") is not False:
                effort = reasoning_cfg.get("effort") or "medium"
                if effort == "minimal":
                    effort = "low"
                payload["reasoning"] = {"effort": effort, "summary": "auto"}
                payload["include"] = ["reasoning.encrypted_content"]

        url = f"{self.base_url.rstrip('/')}/responses"
        headers = codex_cloudflare_headers(self.access_token)

        text_parts: List[str] = []
        tool_calls: List[Dict[str, Any]] = []
        usage: Dict[str, Any] = {}
        response_id = ""
        terminal_status = "completed"

        with httpx.Client(timeout=httpx.Timeout(self.timeout)) as client:
            with client.stream("POST", url, headers=headers, json=payload) as resp:
                if resp.status_code >= 400:
                    body = resp.read().decode("utf-8", errors="replace")[:1000]
                    raise RuntimeError(f"Codex OAuth request failed: {resp.status_code} {body}")

                for event in _parse_sse_lines(resp.iter_lines()):
                    etype = str(_event_get(event, "type", ""))
                    if etype == "error":
                        raise RuntimeError(f"Codex OAuth stream error: {event}")
                    if "output_text.delta" in etype:
                        delta = _event_get(event, "delta", "") or ""
                        if delta:
                            text_parts.append(str(delta))
                        continue
                    if etype == "response.output_item.done":
                        item = _event_get(event, "item", {}) or {}
                        if isinstance(item, dict) and item.get("type") == "function_call":
                            raw_args = item.get("arguments") or "{}"
                            try:
                                parsed_args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                            except Exception:
                                parsed_args = {"_raw": raw_args}
                            tool_calls.append({
                                "name": item.get("name", ""),
                                "args": parsed_args,
                                "id": item.get("call_id") or item.get("id") or f"call_{len(tool_calls)+1}",
                            })
                        elif isinstance(item, dict) and item.get("type") == "message":
                            for part in item.get("content") or []:
                                if isinstance(part, dict) and part.get("type") in {"output_text", "text"}:
                                    txt = part.get("text") or ""
                                    if txt:
                                        text_parts.append(str(txt))
                        continue
                    if etype in {"response.completed", "response.incomplete", "response.failed"}:
                        terminal_status = etype.replace("response.", "")
                        robj = _event_get(event, "response", {}) or {}
                        if isinstance(robj, dict):
                            usage = robj.get("usage") or {}
                            response_id = robj.get("id") or ""
                        break

        content = "".join(text_parts).strip()
        if stop and content:
            for marker in stop:
                if marker and marker in content:
                    content = content.split(marker, 1)[0]

        additional_kwargs: Dict[str, Any] = {
            "codex_status": terminal_status,
            "response_id": response_id,
        }
        msg_kwargs: Dict[str, Any] = {"content": content, "additional_kwargs": additional_kwargs}
        if tool_calls:
            msg_kwargs["tool_calls"] = tool_calls

        ai_msg = AIMessage(**msg_kwargs)
        generation = ChatGeneration(message=ai_msg)
        llm_output = {
            "token_usage": {
                "prompt_tokens": usage.get("input_tokens", 0) if isinstance(usage, dict) else 0,
                "completion_tokens": usage.get("output_tokens", 0) if isinstance(usage, dict) else 0,
                "total_tokens": usage.get("total_tokens", 0) if isinstance(usage, dict) else 0,
            },
            "model_name": model,
        }
        return ChatResult(generations=[generation], llm_output=llm_output)


def build_codex_oauth_chat_model(
    *,
    model: str,
    access_token: str,
    base_url: str = DEFAULT_CODEX_BASE_URL,
    timeout: float = 180.0,
) -> ChatCodexOAuth:
    return ChatCodexOAuth(
        model_name=model or "gpt-5-codex",
        access_token=access_token,
        base_url=(base_url or DEFAULT_CODEX_BASE_URL).rstrip("/"),
        timeout=timeout,
    )
