from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Optional


@dataclass
class LLMMessage:
    role: Literal["system", "user", "assistant"]
    content: str


@dataclass
class LLMRequest:
    task_id: str
    agent_name: str
    purpose: str
    messages: list[dict[str, str]]
    model_alias: str
    max_output_tokens: int = 1000
    temperature: float = 0.1
    prompt_version: str = "v1"
    cacheable: bool = True
    response_format_json: bool = True


@dataclass
class LLMResponse:
    content: str
    provider: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_ms: int
    finish_reason: str = "stop"
    cached: bool = False
    retry_count: int = 0


class LLMGatewayError(Exception):
    """Base error raised by LLMGateway with structured category."""

    def __init__(
        self,
        message: str,
        category: str = "provider_error",
        status_code: Optional[int] = None,
        retry_after_seconds: Optional[float] = None,
        retryable: bool = False,
    ):
        super().__init__(message)
        self.category = category
        self.status_code = status_code
        self.retry_after_seconds = retry_after_seconds
        self.retryable = retryable


class BudgetExhaustedError(LLMGatewayError):
    def __init__(self, message: str):
        super().__init__(message, category="budget_exhausted", retryable=False)
