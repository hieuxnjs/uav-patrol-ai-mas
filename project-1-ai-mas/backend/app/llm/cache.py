from __future__ import annotations

import hashlib
import json
import time
from typing import Optional

from app.llm.types import LLMRequest, LLMResponse


class LLMCache:
    """Deterministic response cache keyed by provider/model + messages + params + prompt_version."""

    def __init__(self, ttl_seconds: int = 3600):
        self.ttl_seconds = ttl_seconds
        self._store: dict[str, tuple[float, LLMResponse]] = {}

    @staticmethod
    def build_key(provider: str, model: str, request: LLMRequest) -> str:
        payload = {
            "provider": provider,
            "model": model,
            "messages": request.messages,
            "temperature": request.temperature,
            "max_output_tokens": request.max_output_tokens,
            "prompt_version": request.prompt_version,
        }
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def get(self, key: str) -> Optional[LLMResponse]:
        entry = self._store.get(key)
        if not entry:
            return None
        expires_at, response = entry
        if time.time() > expires_at:
            self._store.pop(key, None)
            return None
        return LLMResponse(
            content=response.content,
            provider=response.provider,
            model=response.model,
            prompt_tokens=0,
            completion_tokens=0,
            total_tokens=0,
            latency_ms=1,
            finish_reason=response.finish_reason,
            cached=True,
            retry_count=0,
        )

    def set(self, key: str, response: LLMResponse) -> None:
        self._store[key] = (time.time() + self.ttl_seconds, response)

    def clear(self) -> None:
        self._store.clear()
