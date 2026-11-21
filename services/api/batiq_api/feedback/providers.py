"""LLM providers behind one interface. No vendor logic leaks into metrics.

Both providers receive the same system prompt, the same compact payload and
the same strict JSON Schema, and return the parsed JSON object (unvalidated —
validation happens in :mod:`.service`).
"""

from __future__ import annotations

import json
import random
import time
from typing import Any, Protocol

import httpx

from .prompt import SYSTEM_PROMPT


class ProviderError(Exception):
    def __init__(self, code: str, message: str = ""):
        super().__init__(f"{code}: {message}")
        self.code = code


class FeedbackProvider(Protocol):
    name: str
    model: str

    def generate(self, payload: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]: ...


class GrokProvider:
    """xAI Grok via the OpenAI-compatible Chat Completions endpoint with structured outputs."""

    name = "grok"

    def __init__(self, api_key: str, model: str, base_url: str, timeout_s: float = 45.0, max_retries: int = 2) -> None:
        self.model = model
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        self._timeout = httpx.Timeout(timeout_s, connect=10.0)
        self._retries = max_retries

    def generate(self, payload: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": json.dumps(payload, separators=(",", ":"))},
            ],
            "response_format": {"type": "json_schema", "json_schema": {"name": "batiq_feedback", "schema": schema, "strict": True}},
            "temperature": 0.3,
        }
        last: Exception | None = None
        for attempt in range(self._retries + 1):
            try:
                with httpx.Client(timeout=self._timeout) as client:
                    r = client.post(self._url, headers=self._headers, json=body)
                if r.status_code == 429 or r.status_code >= 500:
                    last = ProviderError("provider_unavailable", f"HTTP {r.status_code}")
                elif r.status_code >= 400:
                    raise ProviderError("provider_rejected", f"HTTP {r.status_code}")
                else:
                    data = r.json()
                    choice = data["choices"][0]
                    if choice.get("finish_reason") not in (None, "stop"):
                        raise ProviderError("provider_incomplete", str(choice.get("finish_reason")))
                    content = choice["message"].get("content") or ""
                    return json.loads(content)
            except (httpx.TimeoutException, httpx.TransportError) as e:
                last = ProviderError("provider_timeout", type(e).__name__)
            except (KeyError, IndexError, json.JSONDecodeError) as e:
                raise ProviderError("provider_bad_response", type(e).__name__) from e
            if attempt < self._retries:
                time.sleep(min(8.0, 1.5 * 2**attempt + random.random()))
        raise last or ProviderError("provider_unavailable")


class ClaudeProvider:
    """Anthropic Claude via the official SDK with structured outputs (``output_config.format``)."""

    name = "claude"

    def __init__(self, api_key: str, model: str, timeout_s: float = 45.0, max_retries: int = 2) -> None:
        import anthropic

        self.model = model
        self._anthropic = anthropic
        self._client = anthropic.Anthropic(api_key=api_key, timeout=timeout_s, max_retries=max_retries)

    def generate(self, payload: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
        a = self._anthropic
        try:
            # Server-side fallback: if the request is declined by a safety classifier, the API
            # re-runs it on a suitable fallback model within the same call.
            response = self._client.beta.messages.create(
                model=self.model,
                max_tokens=16000,
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": json.dumps(payload, separators=(",", ":"))}],
                output_config={"effort": "medium", "format": {"type": "json_schema", "schema": schema}},
            )
        except a.RateLimitError as e:
            raise ProviderError("provider_unavailable", "rate limited") from e
        except a.APIStatusError as e:
            code = "provider_unavailable" if e.status_code >= 500 else "provider_rejected"
            raise ProviderError(code, f"HTTP {e.status_code}") from e
        except a.APIConnectionError as e:
            raise ProviderError("provider_timeout", type(e).__name__) from e
        if response.stop_reason == "refusal":
            raise ProviderError("provider_refused", str(getattr(response.stop_details, "category", None)))
        if response.stop_reason == "max_tokens":
            raise ProviderError("provider_incomplete", "max_tokens")
        text = next((b.text for b in response.content if b.type == "text"), None)
        if not text:
            raise ProviderError("provider_bad_response", "no text block")
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            raise ProviderError("provider_bad_response", "invalid JSON") from e
