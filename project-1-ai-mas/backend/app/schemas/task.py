from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class TaskConstraints(BaseModel):
    max_changed_files: int = Field(default=5, ge=1, le=12)
    max_repair_attempts: int = Field(default=3, ge=0, le=3)
    require_human_approval: bool = True
    test_command_id: str = "auto"  # auto | maven_test | pytest


class TaskCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=5, max_length=8000)
    constraints: TaskConstraints = Field(default_factory=TaskConstraints)


class TaskOut(BaseModel):
    id: str
    project_id: str
    created_by: str
    title: str
    request: str
    constraints_json: dict[str, Any]
    status: str
    current_node: str
    repair_count: int
    error_message: Optional[str] = None
    state_json: dict[str, Any]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ConfirmRequirementsRequest(BaseModel):
    approved: bool = True
    clarifications: str = Field(default="", max_length=4000)
    updated_summary: Optional[str] = None


class ApproveDesignRequest(BaseModel):
    approved: bool = True
    comment: str = Field(default="", max_length=2000)
    allowed_files_override: Optional[list[str]] = None


class ApprovalDecisionRequest(BaseModel):
    comment: str = Field(default="", max_length=2000)


class ArtifactOut(BaseModel):
    id: str
    task_id: str
    type: str
    version: int
    content_json: dict[str, Any]
    created_by_agent: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TestRunOut(BaseModel):
    id: str
    task_id: str
    patch_id: Optional[str]
    command: str
    exit_code: int
    stdout_ref: str
    stderr_ref: str
    result_json: dict[str, Any]
    duration_ms: int
    created_at: datetime

    model_config = {"from_attributes": True}


class LLMUsageOut(BaseModel):
    id: str
    task_id: str
    agent_run_id: Optional[str]
    agent_name: str
    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    latency_ms: int
    status: str
    retry_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


class TaskUsageSummaryOut(BaseModel):
    task_id: str
    total_calls: int
    total_input_tokens: int
    total_output_tokens: int
    total_tokens: int
    max_calls_budget: int
    max_tokens_budget: int
    records: list[LLMUsageOut]


class AuditLogOut(BaseModel):
    id: str
    task_id: Optional[str]
    actor: str
    action: str
    resource_type: str
    resource_id: str
    metadata_json: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}
