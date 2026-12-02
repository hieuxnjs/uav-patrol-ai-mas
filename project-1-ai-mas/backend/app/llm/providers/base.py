from __future__ import annotations

from abc import ABC, abstractmethod

import httpx

from app.llm.types import LLMGatewayError, LLMRequest, LLMResponse


class BaseLLMProvider(ABC):
    name: str

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if this provider has credentials/endpoint ready."""

    @abstractmethod
    async def generate(self, request: LLMRequest, model: str, timeout_seconds: int) -> LLMResponse:
        """Invoke the upstream model and return a normalized LLMResponse."""


def classify_http_error(resp: httpx.Response, provider: str) -> LLMGatewayError:
    status = resp.status_code
    body_lower = resp.text[:500].lower()

    if status == 429:
        retry_after = None
        if "retry-after" in resp.headers:
            try:
                retry_after = float(resp.headers["retry-after"])
            except ValueError:
                retry_after = None
        return LLMGatewayError(
            f"{provider} rate limit (429)",
            category="rate_limit",
            status_code=429,
            retry_after_seconds=retry_after,
            retryable=True,
        )

    if status in (401, 403):
        return LLMGatewayError(
            f"{provider} authentication/permission failed ({status}). Check API key configuration.",
            category="auth_error",
            status_code=status,
            retryable=False,
        )

    if status == 400 and ("context" in body_lower or "token" in body_lower or "length" in body_lower):
        return LLMGatewayError(
            f"{provider} context length exceeded ({status}).",
            category="context_length_exceeded",
            status_code=status,
            retryable=False,
        )

    if status >= 500:
        return LLMGatewayError(
            f"{provider} server error ({status}).",
            category="server_error",
            status_code=status,
            retryable=True,
        )

    return LLMGatewayError(
        f"{provider} request failed ({status}).",
        category="provider_error",
        status_code=status,
        retryable=False,
    )
