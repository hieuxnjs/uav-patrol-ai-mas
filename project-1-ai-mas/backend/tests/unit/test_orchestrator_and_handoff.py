from __future__ import annotations

import json
from pathlib import Path

from app.llm.token_budget import estimate_tokens
from app.prompt_engineering.evaluations.metrics import (
    AgentEvalSample,
    compute_eval_metrics,
    should_promote_prompt,
)
from app.schemas.handoff import (
    build_architect_to_developer_handoff,
    build_ba_to_architect_handoff,
    build_tester_to_developer_handoff,
)

APP_ROOT = Path(__file__).resolve().parents[2] / "app"


def test_orchestrator_charter_skills_and_contracts_compact():
    orch_dir = APP_ROOT / "agents" / "orchestrator"
    assert (orch_dir / "AGENT.md").exists()
    for skill in ("langgraph-workflow", "agent-communication-handoff", "prompt-optimization-eval"):
        txt = (orch_dir / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
        assert estimate_tokens(txt) <= 450, f"Skill {skill} exceeded compact budget"

    contracts_dir = APP_ROOT / "communication" / "contracts"
    for name in ("ba_to_architect.json", "architect_to_developer.json", "developer_to_tester.json"):
        data = json.loads((contracts_dir / name).read_text(encoding="utf-8"))
        assert "required_payload_fields" in data
        assert "constraints" in data


def test_structured_handoff_builders_enforce_constraints():
    ba_msg = build_ba_to_architect_handoff(
        task_id="TASK-001",
        correlation_id="PROJECT-001",
        ba_artifact={
            "artifact_version": 1,
            "summary": "Detect person in restricted zone",
            "functional_requirements": [{"id": "FR-001", "description": "Detect person"}],
            "non_functional_requirements": [{"id": "NFR-001", "description": "Idempotent eventId"}],
            "user_stories": [{"id": "US-01", "actor": "Admin", "action": "Alert", "value": "Safety"}],
            "acceptance_criteria": [{"id": "AC-01", "given": "Active", "when": "Intrusion", "then": "Alert"}],
        },
    )
    assert ba_msg.sender == "BA"
    assert ba_msg.recipient == "ARCHITECT"
    assert ba_msg.payload["requirement_ids"] == ["FR-001", "NFR-001"]
    assert ba_msg.constraints["do_not_invent_missing_requirements"] is True

    arch_msg = build_architect_to_developer_handoff(
        task_id="TASK-002",
        correlation_id="PROJECT-001",
        architecture_artifact={
            "artifact_version": 2,
            "design_summary": "Add restricted zone check",
            "impacted_components": ["DetectionService"],
            "allowed_files": ["src/main/java/DetectionService.java"],
            "implementation_steps": ["Validate polygon"],
            "test_plan": ["DetectionServiceTest"],
            "backend_skills": ["spring-boot-engineering", "concurrency-control"],
        },
        ba_artifact={"acceptance_criteria": [{"id": "AC-01", "given": "g", "when": "w", "then": "t"}]},
    )
    assert arch_msg.sender == "ARCHITECT"
    assert arch_msg.recipient == "DEVELOPER"
    assert arch_msg.constraints["do_not_modify_api_contract_without_approval"] is True
    assert arch_msg.payload["backend_skills"] == ["spring-boot-engineering", "concurrency-control"]

    tester_msg = build_tester_to_developer_handoff(
        task_id="TASK-002",
        qa_report={
            "category": "race_condition",
            "failure_summary": "Duplicate job claim",
            "bugs": [{"bug_id": "BUG_001", "severity": "HIGH", "description": "Two workers claimed job"}],
            "repair_hint": "Use atomic UPDATE",
            "recommendation": "RETURN_TO_DEVELOPER",
        },
    )
    assert tester_msg.message_type == "REPAIR_REQUEST"
    assert tester_msg.constraints["do_not_disable_tests"] is True


def test_offline_prompt_eval_metrics_and_promotion_gate():
    baseline = compute_eval_metrics(
        [
            AgentEvalSample(True, True, 4, 4, 5, 5, 12000, 3000, 0, False),
            AgentEvalSample(True, True, 4, 4, 5, 5, 13000, 3200, 1, False),
        ]
    )
    # Candidate reduces tokens but breaks schema validity -> MUST reject
    cheaper_broken = compute_eval_metrics(
        [
            AgentEvalSample(True, False, 4, 4, 5, 5, 8000, 2000, 1, False),
            AgentEvalSample(True, True, 4, 4, 5, 5, 8500, 2100, 0, False),
        ]
    )
    promote_bad, reason_bad = should_promote_prompt(baseline, cheaper_broken)
    assert promote_bad is False
    assert "Schema validity" in reason_bad

    # Candidate preserves quality and cuts tokens -> approve for human review
    better = compute_eval_metrics(
        [
            AgentEvalSample(True, True, 4, 4, 5, 5, 9500, 2500, 0, False),
            AgentEvalSample(True, True, 4, 4, 5, 5, 9800, 2600, 0, False),
        ]
    )
    promote_ok, _ = should_promote_prompt(baseline, better)
    assert promote_ok is True
