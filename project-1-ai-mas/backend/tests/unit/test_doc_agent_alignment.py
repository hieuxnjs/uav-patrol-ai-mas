from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.agents.architect_agent import ArchitectAgent
from app.agents.ba_agent import BAAgent
from app.agents.developer_agent import DeveloperAgent
from app.agents.qa_agent import QAAgent
from app.llm.gateway import LLMGateway
from app.llm.providers.base import BaseLLMProvider
from app.llm.token_budget import estimate_tokens
from app.llm.types import LLMRequest, LLMResponse
from app.sandbox.docker_runner import collect_k6_summary
from app.sandbox.runner import SandboxResult, SandboxRunner


class CapturingProvider(BaseLLMProvider):
    name = "gemini"

    def __init__(self, payload: dict):
        self.payload = payload
        self.requests: list[LLMRequest] = []

    def is_configured(self) -> bool:
        return True

    async def generate(self, request: LLMRequest, model: str, timeout_seconds: int) -> LLMResponse:
        self.requests.append(request)
        return LLMResponse(
            content=json.dumps(self.payload),
            provider="gemini",
            model=model,
            prompt_tokens=100,
            completion_tokens=80,
            total_tokens=180,
            latency_ms=10,
        )


class StubSandboxRunner(SandboxRunner):
    def __init__(self, result: SandboxResult):
        self.result = result

    def run_command(self, workspace_path: Path, command_id: str) -> SandboxResult:
        return self.result


@pytest.mark.asyncio
async def test_ba_agent_injects_sdd_skills_within_budget():
    provider = CapturingProvider(
        {
            "status": "READY_FOR_ARCHITECT",
            "summary": "Detect intrusion",
            "user_stories": [{"id": "US-01", "actor": "Admin", "action": "Alert", "value": "Safety"}],
            "acceptance_criteria": [{"id": "AC-01", "given": "Active", "when": "Intrusion", "then": "Notify"}],
        }
    )
    gw = LLMGateway(providers={"gemini": provider, "groq": provider})
    agent = BAAgent(gw)
    out, _, _ = await agent.run(
        task_id="t-doc-1",
        user_request="Hệ thống phát hiện người xâm nhập vùng cấm bằng video UAV và cảnh báo realtime",
        project_summary="UAV Patrol",
        glossary="",
        constraints={},
    )
    assert out.status == "READY_FOR_ARCHITECT"
    req = provider.requests[0]
    joined = "\n".join(m["content"] for m in req.messages)
    assert "[BA SKILL: requirement-analysis]" in joined
    assert "[BA SKILL: user-story-use-case]" in joined
    assert estimate_tokens(joined) <= 3000


@pytest.mark.asyncio
async def test_architect_agent_injects_fe_and_be_skills_into_prompt_and_schema():
    # FE path
    fe_provider = CapturingProvider(
        {
            "design_summary": "Live monitoring page",
            "allowed_files": ["src/pages/LiveMonitoringPage.tsx"],
            "implementation_steps": ["Build split canvas"],
            "test_plan": ["npm run build"],
            "ui_spec": {"page": "LiveMonitoring", "components": ["LiveVideoPanel", "PatrolMap"]},
        }
    )
    arch_fe = ArchitectAgent(LLMGateway(providers={"gemini": fe_provider, "github": fe_provider}))
    out_fe, _, _ = await arch_fe.run(
        task_id="t-doc-2",
        ba_artifact={"summary": "Build Live Monitoring page with video and map", "acceptance_criteria": []},
        project_summary="UAV Patrol Dashboard",
        language="typescript",
        framework="react",
        file_tree=["node_modules/a.js", "src/App.tsx"],
    )
    assert out_fe.ui_spec is not None
    fe_prompt = fe_provider.requests[0].messages[1]["content"]
    assert "[UI DESIGN SKILL]" in fe_prompt
    assert "Screen spec (LiveMonitoring)" in fe_prompt
    assert '"ui_spec"' in fe_prompt

    # Java Backend N+1 path
    be_provider = CapturingProvider(
        {
            "design_summary": "Fix N+1 query with DTO projection",
            "allowed_files": ["src/main/java/DetectionRepository.java"],
            "implementation_steps": ["Add projection"],
            "test_plan": ["DetectionRepositoryTest"],
            "backend_skills": ["spring-boot-engineering", "jpa-query-performance"],
        }
    )
    arch_be = ArchitectAgent(LLMGateway(providers={"gemini": be_provider, "github": be_provider}))
    out_be, _, _ = await arch_be.run(
        task_id="t-doc-3",
        ba_artifact={"summary": "Fix slow N+1 query on detections list pagination", "acceptance_criteria": []},
        project_summary="UAV Backend",
        language="java",
        framework="spring-boot",
        file_tree=["pom.xml", "src/main/java/DetectionRepository.java"],
    )
    assert out_be.backend_skills == ["spring-boot-engineering", "jpa-query-performance"]
    be_prompt = be_provider.requests[0].messages[1]["content"]
    assert "[BACKEND SKILL: jpa-query-performance]" in be_prompt
    assert '"backend_skills"' in be_prompt


@pytest.mark.asyncio
async def test_developer_agent_applies_fe_and_be_skills_and_restores_output_cap(tmp_path: Path):
    (tmp_path / "src/pages").mkdir(parents=True)
    (tmp_path / "src/pages/LiveMonitoringPage.tsx").write_text("export function LiveMonitoringPage(){}\n", encoding="utf-8")

    dev_provider = CapturingProvider(
        {
            "patch": "--- a/src/pages/LiveMonitoringPage.tsx\n+++ b/src/pages/LiveMonitoringPage.tsx\n@@ -1 +1 @@\n-old\n+new\n",
            "changed_files": ["src/pages/LiveMonitoringPage.tsx"],
            "summary": "Build LiveMonitoring",
            "commands_to_test": ["frontend_build"],
        }
    )
    dev = DeveloperAgent(LLMGateway(providers={"gemini": dev_provider, "github": dev_provider, "groq": dev_provider}))
    assert dev.max_output_tokens == 1500
    await dev.run(
        task_id="t-doc-4",
        workspace_path=tmp_path,
        architecture_artifact={
            "allowed_files": ["src/pages/LiveMonitoringPage.tsx"],
            "implementation_steps": ["Render video and map"],
            "test_plan": ["frontend_build"],
            "ui_spec": {"page": "LiveMonitoring", "components": ["LiveVideoPanel", "PatrolMap"]},
        },
        ba_artifact={"acceptance_criteria": []},
    )
    assert dev.max_output_tokens == 1500
    assert dev_provider.requests[0].max_output_tokens == 2400
    prompt = dev_provider.requests[0].messages[1]["content"]
    assert "Screen Layout Guide (LiveMonitoring)" in prompt
    assert "[FRONTEND DESIGN SKILL]" in prompt
    assert "[TAILWIND DESIGN SKILL]" in prompt


@pytest.mark.asyncio
async def test_qa_agent_injects_tester_skills_on_failure_and_parses_k6(tmp_path: Path):
    fail_res = SandboxResult(
        command="mvn test",
        exit_code=1,
        stdout="",
        stderr="OptimisticLockingFailureException: Two workers claimed same video job",
        duration_ms=250,
        test_summary={"total": 3, "passed": 2, "failed": 1, "skipped": 0, "failures": []},
    )
    qa_provider = CapturingProvider(
        {
            "category": "race_condition",
            "failure_summary": "Concurrent job claim race condition",
            "uncovered_criteria": ["AC-01"],
            "repair_hint": "Use atomic UPDATE ... WHERE owner IS NULL",
            "bugs": [
                {
                    "bug_id": "BUG_001",
                    "severity": "HIGH",
                    "category": "race_condition",
                    "description": "Two workers claimed same job",
                    "reproduction_steps": ["Start 2 workers"],
                    "evidence": "OptimisticLockingFailureException",
                    "suggested_area": "JobClaimService",
                }
            ],
            "recommendation": "RETURN_TO_DEVELOPER",
        }
    )
    qa = QAAgent(
        gateway=LLMGateway(providers={"groq": qa_provider, "gemini": qa_provider}),
        sandbox_runner=StubSandboxRunner(fail_res),
    )
    report, _, _, _ = await qa.run(
        task_id="t-doc-5",
        workspace_path=tmp_path,
        language="java",
        requested_command_id="maven_test",
        ba_artifact={"acceptance_criteria": [{"id": "AC-01", "given": "g", "when": "w", "then": "t"}]},
        patch_diff="--- a/JobClaimService.java",
    )
    assert report.bugs[0].bug_id == "BUG_001"
    assert report.recommendation == "RETURN_TO_DEVELOPER"
    qa_prompt = qa_provider.requests[0].messages[1]["content"]
    assert "[TESTER SKILL: concurrency-testing]" in qa_prompt
    assert "[TESTER SKILL: bug-analysis]" in qa_prompt

    # Verify k6 summary parser
    target_dir = tmp_path / "target"
    target_dir.mkdir(exist_ok=True)
    (target_dir / "k6-summary.json").write_text(
        json.dumps(
            {
                "metrics": {
                    "http_req_failed": {"thresholds": {"rate<0.01": {"ok": True}}, "values": {"rate": 0.0}},
                    "http_req_duration": {"thresholds": {"p(95)<300": {"ok": False}}, "values": {"p(95)": 450.2}},
                }
            }
        ),
        encoding="utf-8",
    )
    k6_sum = collect_k6_summary(tmp_path)
    assert k6_sum["total"] == 2
    assert k6_sum["passed"] == 1
    assert k6_sum["failed"] == 1
    assert k6_sum["failures"][0]["test"] == "k6.http_req_duration"
