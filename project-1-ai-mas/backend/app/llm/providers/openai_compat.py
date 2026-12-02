from __future__ import annotations

import time
from typing import Any

import httpx

from app.core.config import get_settings
from app.llm.providers.base import BaseLLMProvider, classify_http_error
from app.llm.types import LLMGatewayError, LLMRequest, LLMResponse


class OpenAICompatibleProvider(BaseLLMProvider):
    endpoint_url: str = ""

    def _api_key(self) -> str:
        return ""

    def _extra_headers(self) -> dict[str, str]:
        return {}

    def is_configured(self) -> bool:
        return bool(self._api_key())

    async def generate(self, request: LLMRequest, model: str, timeout_seconds: int) -> LLMResponse:
        api_key = self._api_key()
        if not api_key:
            raise LLMGatewayError(f"{self.name} API key not configured", category="auth_error", status_code=401)

        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        headers.update(self._extra_headers())

        payload: dict[str, Any] = {
            "model": model,
            "messages": request.messages,
            "temperature": request.temperature,
            "max_tokens": request.max_output_tokens,
        }
        if request.response_format_json:
            payload["response_format"] = {"type": "json_object"}

        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            resp = await client.post(self.endpoint_url, headers=headers, json=payload)
        latency_ms = int((time.perf_counter() - start) * 1000)

        if resp.status_code != 200:
            raise classify_http_error(resp, self.name)

        data = resp.json()
        choices = data.get("choices") or []
        content = choices[0]["message"]["content"] if choices else ""
        finish_reason = str(choices[0].get("finish_reason", "stop")) if choices else "stop"
        usage = data.get("usage", {})
        prompt_tokens = int(usage.get("prompt_tokens", 0))
        completion_tokens = int(usage.get("completion_tokens", 0))
        total_tokens = int(usage.get("total_tokens", prompt_tokens + completion_tokens))

        return LLMResponse(
            content=content,
            provider=self.name,
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            latency_ms=latency_ms,
            finish_reason=finish_reason,
        )


class GroqProvider(OpenAICompatibleProvider):
    name = "groq"
    endpoint_url = "https://api.groq.com/openai/v1/chat/completions"

    def _api_key(self) -> str:
        return get_settings().groq_api_key.strip()


class OpenRouterProvider(OpenAICompatibleProvider):
    name = "openrouter"
    endpoint_url = "https://openrouter.ai/api/v1/chat/completions"

    def _api_key(self) -> str:
        return get_settings().openrouter_api_key.strip()

    def _extra_headers(self) -> dict[str, str]:
        return {"HTTP-Referer": "https://ai-mas.local", "X-Title": "AI MAS"}


class GitHubModelsProvider(OpenAICompatibleProvider):
    """GitHub Models free-tier inference provider (PDF 1 Section 10)."""

    name = "github"
    endpoint_url = "https://models.inference.ai.azure.com/chat/completions"

    def _api_key(self) -> str:
        return get_settings().github_models_token.strip()
