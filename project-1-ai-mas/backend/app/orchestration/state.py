from __future__ import annotations

from typing import Any, Optional, TypedDict


class TaskGraphState(TypedDict, total=False):
    task_id: str
    project_id: str
    user_request: str
    project_context: dict[str, Any]
    constraints: dict[str, Any]

    ba_result: Optional[dict[str, Any]]
    ba_approved: bool
    clarifications: str

    architecture_result: Optional[dict[str, Any]]
    architecture_approved: bool

    patch_ref: Optional[str]
    patch_diff: str
    base_commit: str
    branch_name: str
    workspace_path: str
    changed_files: list[str]
    patch_error: Optional[str]

    test_report: Optional[dict[str, Any]]
    repair_count: int

    approval_status: str  # pending | approved | rejected
    approval_comment: str
    deployment_status: str  # not_started | success | failed

    usage_summary: dict[str, Any]
    status: str
    current_node: str
    awaiting_gate: Optional[str]
    error_message: Optional[str]
