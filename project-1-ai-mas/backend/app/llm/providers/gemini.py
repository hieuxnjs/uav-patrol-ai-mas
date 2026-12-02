from __future__ import annotations

import time
from typing import Any

import httpx

from app.core.config import get_settings
from app.llm.providers.base import BaseLLMProvider, classify_http_error
from app.llm.types import LLMGatewayError, LLMRequest, LLMResponse


class GeminiProvider(BaseLLMProvider):
    name = "gemini"

    def is_configured(self) -> bool:
        return bool(get_settings().gemini_api_key.strip())

    async def generate(self, request: LLMRequest, model: str, timeout_seconds: int) -> LLMResponse:
        api_key = get_settings().gemini_api_key.strip()
        if not api_key:
            raise LLMGatewayError("GEMINI_API_KEY not configured", category="auth_error", status_code=401)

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

        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            resp = await client.post(url, headers={"x-goog-api-key": api_key}, json=payload)
        latency_ms = int((time.perf_counter() - start) * 1000)

        if resp.status_code != 200:
            raise classify_http_error(resp, self.name)

        data = resp.json()
        candidates = data.get("candidates") or []
        text = ""
        finish_reason = "stop"
        if candidates:
            parts = candidates[0].get("content", {}).get("parts", [])
            text = "".join(p.get("text", "") for p in parts)
            finish_reason = str(candidates[0].get("finishReason", "STOP")).lower()

        usage = data.get("usageMetadata", {})
        prompt_tokens = int(usage.get("promptTokenCount", 0))
        completion_tokens = int(usage.get("candidatesTokenCount", 0))
        total_tokens = int(usage.get("totalTokenCount", prompt_tokens + completion_tokens))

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
