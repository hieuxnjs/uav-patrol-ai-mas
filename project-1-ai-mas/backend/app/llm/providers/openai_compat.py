from __future__ import annotations

import time
from typing import Any

import httpx

from app.core.config import get_settings
from app.llm.key_pool import ProviderKeyPool
from app.llm.providers.base import BaseLLMProvider, classify_http_error
from app.llm.types import LLMGatewayError, LLMRequest, LLMResponse


class OpenAICompatibleProvider(BaseLLMProvider):
    endpoint_url: str = ""

    def __init__(self, key_pool: ProviderKeyPool | None = None):
        self.key_pool = key_pool or ProviderKeyPool(self.name or "openai_compat")

    def _api_keys(self) -> list[str]:
        single = self._api_key().strip()
        return [single] if single else []

    def _api_key(self) -> str:
        return ""

    def _extra_headers(self) -> dict[str, str]:
        return {}

    def is_configured(self) -> bool:
        return bool(self._api_keys())

    async def generate(self, request: LLMRequest, model: str, timeout_seconds: int) -> LLMResponse:
        keys = self._api_keys()
        if not keys:
            raise LLMGatewayError(f"{self.name} API key not configured", category="auth_error", status_code=401)

        candidates = self.key_pool.candidate_slots(keys)
        if not candidates:
            raise LLMGatewayError(
                f"{self.name} all configured keys are in rate-limit cooldown",
                category="rate_limit",
                status_code=429,
                retryable=True,
            )

        payload: dict[str, Any] = {
            "model": model,
            "messages": request.messages,
            "temperature": request.temperature,
            "max_tokens": request.max_output_tokens,
        }
        if request.response_format_json:
            payload["response_format"] = {"type": "json_object"}

        last_err: LLMGatewayError | None = None
        for slot in candidates:
            headers = {"Authorization": f"Bearer {slot.key}", "Content-Type": "application/json"}
            headers.update(self._extra_headers())

            start = time.perf_counter()
            async with httpx.AsyncClient(timeout=timeout_seconds) as client:
                resp = await client.post(self.endpoint_url, headers=headers, json=payload)
            latency_ms = int((time.perf_counter() - start) * 1000)

            if resp.status_code == 200:
                data = resp.json()
                choices = data.get("choices") or []
                content = choices[0]["message"]["content"] if choices else ""
                finish_reason = str(choices[0].get("finish_reason", "stop")) if choices else "stop"
                usage = data.get("usage", {})
                prompt_tokens = int(usage.get("prompt_tokens", 0))
                completion_tokens = int(usage.get("completion_tokens", 0))
                total_tokens = int(usage.get("total_tokens", prompt_tokens + completion_tokens))

                self.key_pool.mark_success(slot.key, total_tokens=total_tokens)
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

            err = classify_http_error(resp, self.name)
            last_err = err
            if err.category == "rate_limit":
                self.key_pool.mark_rate_limited(slot.key, err.retry_after_seconds)
                continue
            if err.category == "auth_error":
                self.key_pool.mark_rate_limited(slot.key, retry_after_seconds=300.0)
                continue
            self.key_pool.mark_error(slot.key)
            if err.retryable:
                continue
            raise err

        assert last_err is not None
        raise last_err


class GroqProvider(OpenAICompatibleProvider):
    name = "groq"
    endpoint_url = "https://api.groq.com/openai/v1/chat/completions"

    def _api_keys(self) -> list[str]:
        return get_settings().get_provider_keys("groq")


class OpenRouterProvider(OpenAICompatibleProvider):
    name = "openrouter"
    endpoint_url = "https://openrouter.ai/api/v1/chat/completions"

    def _api_keys(self) -> list[str]:
        return get_settings().get_provider_keys("openrouter")

    def _extra_headers(self) -> dict[str, str]:
        return {"HTTP-Referer": "https://ai-mas.local", "X-Title": "AI MAS"}


class GitHubModelsProvider(OpenAICompatibleProvider):
    """GitHub Models free-tier inference provider (PDF 1 Section 10)."""

    name = "github"
    endpoint_url = "https://models.inference.ai.azure.com/chat/completions"

    def _api_keys(self) -> list[str]:
        return get_settings().get_provider_keys("github")
