from __future__ import annotations

import json
from typing import Any, Literal

from pydantic import BaseModel, Field


class AgentHandoffMessage(BaseModel):
    """Standardized inter-agent handoff envelope (Layer 2 Communication)."""

    task_id: str = Field(min_length=1, max_length=64)
    correlation_id: str = Field(min_length=1, max_length=64)
    sender: Literal["ORCHESTRATOR", "BA", "ARCHITECT", "DEVELOPER", "TESTER", "REPAIR"]
    recipient: Literal["ORCHESTRATOR", "BA", "ARCHITECT", "DEVELOPER", "TESTER", "REPAIR"]
    message_type: Literal["TASK_HANDOFF", "REPAIR_REQUEST", "STATUS_REPORT"] = "TASK_HANDOFF"
    payload: dict[str, Any] = Field(default_factory=dict)
    constraints: dict[str, bool] = Field(default_factory=dict)
    status: Literal["READY", "NEEDS_CLARIFICATION", "FAILED", "PASSED"] = "READY"

    def to_compact_json(self) -> str:
        return json.dumps(self.model_dump(exclude_none=True), ensure_ascii=False, separators=(",", ":"))


def build_ba_to_architect_handoff(
    task_id: str,
    ba_artifact: dict[str, Any],
    correlation_id: str = "",
) -> AgentHandoffMessage:
    reqs = [r.get("id") for r in ba_artifact.get("functional_requirements", []) if r.get("id")]
    nfrs = [r.get("id") for r in ba_artifact.get("non_functional_requirements", []) if r.get("id")]
    return AgentHandoffMessage(
        task_id=task_id,
        correlation_id=correlation_id or task_id,
        sender="BA",
        recipient="ARCHITECT",
        message_type="TASK_HANDOFF",
        payload={
            "artifact_type": "REQUIREMENTS_SPEC",
            "artifact_version": ba_artifact.get("artifact_version", 1),
            "summary": ba_artifact.get("summary", ""),
            "requirement_ids": reqs + nfrs,
            "user_stories": ba_artifact.get("user_stories", []),
            "acceptance_criteria": ba_artifact.get("acceptance_criteria", []),
            "assumptions": ba_artifact.get("assumptions", []),
        },
        constraints={
            "must_follow_requirements": True,
            "do_not_invent_missing_requirements": True,
        },
        status="NEEDS_CLARIFICATION" if ba_artifact.get("status") == "NEEDS_CLARIFICATION" else "READY",
    )


def build_architect_to_developer_handoff(
    task_id: str,
    architecture_artifact: dict[str, Any],
    ba_artifact: dict[str, Any],
    correlation_id: str = "",
) -> AgentHandoffMessage:
    payload: dict[str, Any] = {
        "artifact_type": "TECHNICAL_SPEC",
        "artifact_version": architecture_artifact.get("artifact_version", 1),
        "design_summary": architecture_artifact.get("design_summary", ""),
        "components": architecture_artifact.get("impacted_components", []),
        "allowed_files": architecture_artifact.get("allowed_files", []),
        "api_changes": architecture_artifact.get("api_changes", []),
        "implementation_steps": architecture_artifact.get("implementation_steps", []),
        "test_plan": architecture_artifact.get("test_plan", []),
        "acceptance_criteria": ba_artifact.get("acceptance_criteria", []),
    }
    if architecture_artifact.get("ui_spec"):
        payload["ui_spec"] = architecture_artifact["ui_spec"]
    if architecture_artifact.get("backend_skills"):
        payload["backend_skills"] = architecture_artifact["backend_skills"]

    return AgentHandoffMessage(
        task_id=task_id,
        correlation_id=correlation_id or task_id,
        sender="ARCHITECT",
        recipient="DEVELOPER",
        message_type="TASK_HANDOFF",
        payload=payload,
        constraints={
            "follow_architecture": True,
            "do_not_modify_api_contract_without_approval": True,
        },
        status="READY",
    )


def build_tester_to_developer_handoff(
    task_id: str,
    qa_report: dict[str, Any],
    correlation_id: str = "",
) -> AgentHandoffMessage:
    return AgentHandoffMessage(
        task_id=task_id,
        correlation_id=correlation_id or task_id,
        sender="TESTER",
        recipient="DEVELOPER",
        message_type="REPAIR_REQUEST",
        payload={
            "artifact_type": "TEST_REPORT",
            "artifact_version": qa_report.get("artifact_version", 1),
            "category": qa_report.get("category"),
            "failure_summary": qa_report.get("failure_summary", ""),
            "failures": qa_report.get("failures", [])[:5],
            "bugs": qa_report.get("bugs", [])[:3],
            "repair_hint": qa_report.get("repair_hint", ""),
            "recommendation": qa_report.get("recommendation", "RETURN_TO_DEVELOPER"),
        },
        constraints={
            "fix_only_reported_defects": True,
            "do_not_disable_tests": True,
        },
        status="FAILED",
    )
