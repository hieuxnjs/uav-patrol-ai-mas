from __future__ import annotations

import asyncio
import logging
import random
from typing import Callable, Optional

import httpx

from app.core.config import get_settings
from app.llm.cache import LLMCache
from app.llm.providers.base import BaseLLMProvider
from app.llm.providers.gemini import GeminiProvider
from app.llm.providers.ollama import OllamaProvider
from app.llm.providers.openai_compat import GitHubModelsProvider, GroqProvider, OpenRouterProvider
from app.llm.router import ModelRouter, ModelTarget
from app.llm.token_budget import TokenBudgetManager
from app.llm.types import LLMGatewayError, LLMRequest, LLMResponse

logger = logging.getLogger(__name__)


class LLMGateway:
    """Unified provider abstraction with routing, retries, free fallbacks, cache, and budgets."""

    def __init__(
        self,
        router: Optional[ModelRouter] = None,
        cache: Optional[LLMCache] = None,
        budget_manager: Optional[TokenBudgetManager] = None,
        providers: Optional[dict[str, BaseLLMProvider]] = None,
        usage_recorder: Optional[Callable[[LLMRequest, LLMResponse, str], None]] = None,
        usage_counter: Optional[Callable[[str], tuple[int, int, int]]] = None,
    ):
        settings = get_settings()
        self.router = router or ModelRouter()
        self.cache = cache or LLMCache()
        self.budget_manager = budget_manager or TokenBudgetManager()
        self.providers: dict[str, BaseLLMProvider] = providers or {
            "gemini": GeminiProvider(),
            "github": GitHubModelsProvider(),
            "groq": GroqProvider(),
            "openrouter": OpenRouterProvider(),
            "ollama": OllamaProvider(),
        }
        self.usage_recorder = usage_recorder
        self.usage_counter = usage_counter
        self._semaphore = asyncio.Semaphore(settings.llm_max_concurrent_calls)

    async def generate(self, request: LLMRequest) -> LLMResponse:
        settings = get_settings()

        if self.usage_counter is not None:
            task_calls, task_tokens, daily_tokens = self.usage_counter(request.task_id)
            self.budget_manager.check_before_call(task_calls, task_tokens, daily_tokens)

        targets = self.router.resolve(request.model_alias)
        configured_targets: list[ModelTarget] = [
            t for t in targets if t.provider in self.providers and self.providers[t.provider].is_configured()
        ]

        if not configured_targets:
            raise LLMGatewayError(
                "No configured LLM provider available. Set GEMINI_API_KEY, GITHUB_MODELS_TOKEN, GROQ_API_KEY, OPENROUTER_API_KEY, or OLLAMA_BASE_URL.",
                category="config_error",
                retryable=False,
            )

        # Check cache across configured targets
        if request.cacheable:
            for target in configured_targets:
                cache_key = LLMCache.build_key(target.provider, target.model, request)
                cached = self.cache.get(cache_key)
                if cached is not None:
                    self._record_usage(request, cached, "cached")
                    return cached

        last_error: Optional[LLMGatewayError] = None
        async with self._semaphore:
            for target in configured_targets:
                provider = self.providers[target.provider]
                retries = 0
                max_retries = settings.llm_max_retries
                while True:
                    try:
                        response = await provider.generate(
                            request=request,
                            model=target.model,
                            timeout_seconds=settings.llm_default_timeout_seconds,
                        )
                        response.retry_count = retries
                        if request.cacheable:
                            cache_key = LLMCache.build_key(target.provider, target.model, request)
                            self.cache.set(cache_key, response)
                        self._record_usage(request, response, "success")
                        return response
                    except httpx.TimeoutException:
                        err = LLMGatewayError(
                            f"{target.provider} timeout",
                            category="timeout",
                            retryable=True,
                        )
                    except LLMGatewayError as exc:
                        err = exc

                    last_error = err
                    logger.warning(
                        "LLM call failed: %s (%s)",
                        err,
                        err.category,
                        extra={
                            "task_id": request.task_id,
                            "agent_name": request.agent_name,
                            "provider": target.provider,
                            "model": target.model,
                            "status": err.category,
                        },
                    )

                    # Fail fast on auth errors or context length exceeded (Section 7.4)
                    if err.category in ("auth_error", "context_length_exceeded"):
                        self._record_error_usage(request, target, retries, err.category)
                        raise err

                    # On 429: respect bounded Retry-After once or move to free fallback
                    if err.category == "rate_limit":
                        if err.retry_after_seconds is not None and err.retry_after_seconds <= 5.0 and retries < max_retries:
                            retries += 1
                            await asyncio.sleep(err.retry_after_seconds)
                            continue
                        self._record_error_usage(request, target, retries, "rate_limit")
                        break  # Try next free fallback

                    # On 5xx / timeout: exponential backoff with jitter up to max_retries
                    if err.retryable and retries < max_retries:
                        retries += 1
                        backoff = (2 ** (retries - 1)) * 0.5 + random.uniform(0.0, 0.25)
                        await asyncio.sleep(backoff)
                        continue

                    self._record_error_usage(request, target, retries, err.category)
                    break

        assert last_error is not None
        raise last_error

    def _record_usage(self, request: LLMRequest, response: LLMResponse, status: str) -> None:
        if self.usage_recorder:
            self.usage_recorder(request, response, status)

    def _record_error_usage(self, request: LLMRequest, target: ModelTarget, retries: int, status: str) -> None:
        if self.usage_recorder:
            empty_resp = LLMResponse(
                content="",
                provider=target.provider,
                model=target.model,
                prompt_tokens=0,
                completion_tokens=0,
                total_tokens=0,
                latency_ms=0,
                finish_reason=status,
                retry_count=retries,
            )
            self.usage_recorder(request, empty_resp, status)
