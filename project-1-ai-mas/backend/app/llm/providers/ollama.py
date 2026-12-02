from __future__ import annotations

import time
from typing import Any

import httpx

from app.core.config import get_settings
from app.llm.providers.base import BaseLLMProvider, classify_http_error
from app.llm.types import LLMGatewayError, LLMRequest, LLMResponse


class OllamaProvider(BaseLLMProvider):
    name = "ollama"

    def is_configured(self) -> bool:
        return bool(get_settings().ollama_base_url.strip())

    async def generate(self, request: LLMRequest, model: str, timeout_seconds: int) -> LLMResponse:
        base_url = get_settings().ollama_base_url.strip().rstrip("/")
        if not base_url:
            raise LLMGatewayError("OLLAMA_BASE_URL not configured", category="config_error")

        payload: dict[str, Any] = {
            "model": model,
            "messages": request.messages,
            "stream": False,
            "options": {
                "temperature": request.temperature,
                "num_predict": request.max_output_tokens,
            },
        }
        if request.response_format_json:
            payload["format"] = "json"

        start = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=timeout_seconds) as client:
                resp = await client.post(f"{base_url}/api/chat", json=payload)
        except httpx.HTTPError as exc:
            raise LLMGatewayError(f"ollama unreachable: {exc}", category="server_error", retryable=True) from exc
        latency_ms = int((time.perf_counter() - start) * 1000)

        if resp.status_code != 200:
            raise classify_http_error(resp, self.name)

        data = resp.json()
        content = data.get("message", {}).get("content", "")
        prompt_tokens = int(data.get("prompt_eval_count", 0))
        completion_tokens = int(data.get("eval_count", 0))
        return LLMResponse(
            content=content,
            provider=self.name,
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            latency_ms=latency_ms,
            finish_reason="stop",
        )
