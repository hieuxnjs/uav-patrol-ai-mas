from __future__ import annotations

import json

import pytest

from app.agents.ba_agent import BAAgent
from app.agents.base import AgentSchemaError
from app.llm.gateway import LLMGateway
from app.llm.providers.base import BaseLLMProvider
from app.llm.types import LLMRequest, LLMResponse


class SequenceProvider(BaseLLMProvider):
    name = "gemini"

    def __init__(self, outputs: list[str]):
        self.outputs = outputs
        self.idx = 0

    def is_configured(self) -> bool:
        return True

    async def generate(self, request: LLMRequest, model: str, timeout_seconds: int) -> LLMResponse:
        content = self.outputs[min(self.idx, len(self.outputs) - 1)]
        self.idx += 1
        return LLMResponse(
            content=content,
            provider="gemini",
            model=model,
            prompt_tokens=50,
            completion_tokens=40,
            total_tokens=90,
            latency_ms=10,
        )


@pytest.mark.asyncio
async def test_ba_agent_rejects_missing_acceptance_criteria_after_one_retry():
    bad_json = json.dumps({"summary": "Missing AC", "user_stories": [{"id": "US-1", "actor": "u", "action": "a", "value": "v"}]})
    provider = SequenceProvider([bad_json, bad_json])
    gateway = LLMGateway(providers={"gemini": provider})
    agent = BAAgent(gateway)

    with pytest.raises(AgentSchemaError):
        await agent.run(
            task_id="t1",
            user_request="Add validation",
            project_summary="Demo",
            glossary="",
            constraints={},
        )
    # Initial call + exactly 1 schema repair retry
    assert provider.idx == 2


@pytest.mark.asyncio
async def test_ba_agent_recovers_on_single_schema_retry():
    bad_json = "{not valid json"
    good_json = json.dumps(
        {
            "summary": "Validate cart ownership",
            "user_stories": [{"id": "US-01", "actor": "Buyer", "action": "Create order", "value": "Security"}],
            "acceptance_criteria": [{"id": "AC-01", "given": "Logged in", "when": "Foreign cart", "then": "Return 403"}],
            "assumptions": [],
            "open_questions": [],
            "out_of_scope": [],
        }
    )
    provider = SequenceProvider([bad_json, good_json])
    gateway = LLMGateway(providers={"gemini": provider})
    agent = BAAgent(gateway)

    out, _, _ = await agent.run(
        task_id="t1",
        user_request="Add validation",
        project_summary="Demo",
        glossary="",
        constraints={},
    )
    assert out.summary == "Validate cart ownership"
    assert len(out.acceptance_criteria) == 1
    assert provider.idx == 2
