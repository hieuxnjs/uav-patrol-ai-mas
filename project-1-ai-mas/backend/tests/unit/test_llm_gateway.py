from __future__ import annotations

import pytest

from app.llm.cache import LLMCache
from app.llm.gateway import LLMGateway
from app.llm.providers.base import BaseLLMProvider
from app.llm.router import ModelRouter
from app.llm.token_budget import TokenBudgetManager
from app.llm.types import BudgetExhaustedError, LLMGatewayError, LLMRequest, LLMResponse


class FakeProvider(BaseLLMProvider):
    def __init__(self, name: str, behavior):
        self.name = name
        self.behavior = behavior
        self.calls = 0

    def is_configured(self) -> bool:
        return True

    async def generate(self, request: LLMRequest, model: str, timeout_seconds: int) -> LLMResponse:
        self.calls += 1
        result = self.behavior(self.calls, request, model)
        if isinstance(result, Exception):
            raise result
        return result


@pytest.mark.asyncio
async def test_gateway_429_fallbacks_to_free_provider_and_caches():
    p_gemini = FakeProvider(
        "gemini",
        lambda c, req, m: LLMGatewayError("429 rate limited", category="rate_limit", status_code=429),
    )
    p_openrouter = FakeProvider(
        "openrouter",
        lambda c, req, m: LLMResponse(
            content='{"ok": true}',
            provider="openrouter",
            model=m,
            prompt_tokens=100,
            completion_tokens=50,
            total_tokens=150,
            latency_ms=40,
        ),
    )

    recorded: list[tuple[str, int]] = []
    gateway = LLMGateway(
        router=ModelRouter(),
        cache=LLMCache(),
        providers={"gemini": p_gemini, "openrouter": p_openrouter},
        usage_recorder=lambda req, resp, status: recorded.append((status, resp.total_tokens)),
    )

    req = LLMRequest(
        task_id="t1",
        agent_name="BA",
        purpose="test",
        messages=[{"role": "user", "content": "hello"}],
        model_alias="ba",
    )

    resp1 = await gateway.generate(req)
    assert resp1.provider == "openrouter"
    assert resp1.total_tokens == 150
    assert p_gemini.calls == 1
    assert p_openrouter.calls == 1

    # Second identical call hits cache without invoking providers
    resp2 = await gateway.generate(req)
    assert resp2.cached is True
    assert resp2.total_tokens == 0
    assert p_openrouter.calls == 1


@pytest.mark.asyncio
async def test_gateway_401_fails_immediately_without_retry():
    p_gemini = FakeProvider(
        "gemini",
        lambda c, req, m: LLMGatewayError("unauthorized", category="auth_error", status_code=401),
    )
    p_openrouter = FakeProvider(
        "openrouter",
        lambda c, req, m: LLMResponse(
            content="{}", provider="openrouter", model=m, prompt_tokens=1, completion_tokens=1, total_tokens=2, latency_ms=1
        ),
    )
    gateway = LLMGateway(providers={"gemini": p_gemini, "openrouter": p_openrouter})
    req = LLMRequest(
        task_id="t1",
        agent_name="BA",
        purpose="test",
        messages=[{"role": "user", "content": "hi"}],
        model_alias="ba",
    )
    with pytest.raises(LLMGatewayError) as exc:
        await gateway.generate(req)
    assert exc.value.category == "auth_error"
    assert p_gemini.calls == 1
    assert p_openrouter.calls == 0


def test_token_budget_manager_enforces_limits():
    mgr = TokenBudgetManager(max_calls_per_task=12, max_tokens_per_task=18000)
    mgr.check_before_call(task_calls_so_far=5, task_tokens_so_far=5000, daily_tokens_so_far=10000)

    with pytest.raises(BudgetExhaustedError):
        mgr.check_before_call(task_calls_so_far=12, task_tokens_so_far=5000, daily_tokens_so_far=10000)

    with pytest.raises(BudgetExhaustedError):
        mgr.check_before_call(task_calls_so_far=2, task_tokens_so_far=18000, daily_tokens_so_far=10000)
