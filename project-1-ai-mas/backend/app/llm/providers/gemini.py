from __future__ import annotations

import time
from typing import Any

import httpx

from app.core.config import get_settings
from app.llm.key_pool import ProviderKeyPool
from app.llm.providers.base import BaseLLMProvider, classify_http_error
from app.llm.types import LLMGatewayError, LLMRequest, LLMResponse


class GeminiProvider(BaseLLMProvider):
    name = "gemini"

    def __init__(self, key_pool: ProviderKeyPool | None = None):
        self.key_pool = key_pool or ProviderKeyPool("gemini")

    def is_configured(self) -> bool:
        return bool(get_settings().get_provider_keys(self.name))

    async def generate(self, request: LLMRequest, model: str, timeout_seconds: int) -> LLMResponse:
        keys = get_settings().get_provider_keys(self.name)
        if not keys:
            raise LLMGatewayError("GEMINI_API_KEY not configured", category="auth_error", status_code=401)

        candidates = self.key_pool.candidate_slots(keys)
        if not candidates:
            raise LLMGatewayError(
                "gemini all configured keys are in rate-limit cooldown",
                category="rate_limit",
                status_code=429,
                retryable=True,
            )

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        system_parts: list[str] = []
        contents: list[dict[str, Any]] = []
        for msg in request.messages:
            if msg["role"] == "system":
                system_parts.append(msg["content"])
            else:
                role = "user" if msg["role"] == "user" else "model"
                contents.append({"role": role, "parts": [{"text": msg["content"]}]})

        payload: dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": request.temperature,
                "maxOutputTokens": request.max_output_tokens,
            },
        }
        if request.response_format_json:
            payload["generationConfig"]["responseMimeType"] = "application/json"
        if system_parts:
            payload["systemInstruction"] = {"parts": [{"text": "\n".join(system_parts)}]}

        last_err: LLMGatewayError | None = None
        for slot in candidates:
            start = time.perf_counter()
            async with httpx.AsyncClient(timeout=timeout_seconds) as client:
                resp = await client.post(url, headers={"x-goog-api-key": slot.key}, json=payload)
            latency_ms = int((time.perf_counter() - start) * 1000)

            if resp.status_code == 200:
                data = resp.json()
                candidates_out = data.get("candidates") or []
                text = ""
                finish_reason = "stop"
                if candidates_out:
                    parts = candidates_out[0].get("content", {}).get("parts", [])
                    text = "".join(p.get("text", "") for p in parts)
                    finish_reason = str(candidates_out[0].get("finishReason", "STOP")).lower()

                usage = data.get("usageMetadata", {})
                prompt_tokens = int(usage.get("promptTokenCount", 0))
                completion_tokens = int(usage.get("candidatesTokenCount", 0))
                total_tokens = int(usage.get("totalTokenCount", prompt_tokens + completion_tokens))

                self.key_pool.mark_success(slot.key, total_tokens=total_tokens)
                return LLMResponse(
                    content=text,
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
