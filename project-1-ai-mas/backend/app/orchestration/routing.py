from __future__ import annotations

from app.models import TaskStatus
from app.orchestration.state import TaskGraphState


def route_after_validate(state: TaskGraphState) -> str:
    if state.get("status") == TaskStatus.FAILED.value:
        return "stop"
    return "run_ba"


def route_after_ba(state: TaskGraphState) -> str:
    status = state.get("status")
    if status in (TaskStatus.FAILED.value, TaskStatus.BUDGET_EXHAUSTED.value):
        return "stop"
    if state.get("ba_approved"):
        return "run_architect"
    return "wait_user_ba"


def route_after_wait_ba(state: TaskGraphState) -> str:
    if state.get("status") == TaskStatus.REJECTED.value:
        return "stop"
    if state.get("ba_approved"):
        return "run_architect"
    return "run_ba"


def route_after_architect(state: TaskGraphState) -> str:
    status = state.get("status")
    if status in (TaskStatus.FAILED.value, TaskStatus.BUDGET_EXHAUSTED.value):
        return "stop"
    if state.get("architecture_approved"):
        return "run_developer"
    return "wait_arch_approval"


def route_after_wait_arch(state: TaskGraphState) -> str:
    if state.get("status") == TaskStatus.REJECTED.value or not state.get("architecture_approved"):
        return "stop"
    return "run_developer"


def route_after_developer(state: TaskGraphState) -> str:
    status = state.get("status")
    if status in (TaskStatus.FAILED.value, TaskStatus.BUDGET_EXHAUSTED.value):
        return "stop"
    if state.get("patch_error"):
        max_repairs = min(3, int(state.get("constraints", {}).get("max_repair_attempts", 3)))
        if int(state.get("repair_count", 0)) < max_repairs:
            return "run_repair"
        return "stop"
    return "run_qa"


def route_after_qa(state: TaskGraphState) -> str:
    status = state.get("status")
    if status in (TaskStatus.FAILED.value, TaskStatus.BUDGET_EXHAUSTED.value):
        return "stop"
    report = state.get("test_report") or {}
    if report.get("status") == "passed":
        return "human_approval"
    if report.get("category") == "environment_error":
        return "stop"
    max_repairs = min(3, int(state.get("constraints", {}).get("max_repair_attempts", 3)))
    if int(state.get("repair_count", 0)) < max_repairs:
        return "run_repair"
    return "stop"


def route_after_repair(state: TaskGraphState) -> str:
    status = state.get("status")
    if status in (TaskStatus.FAILED.value, TaskStatus.BUDGET_EXHAUSTED.value):
        return "stop"
    if state.get("patch_error"):
        max_repairs = min(3, int(state.get("constraints", {}).get("max_repair_attempts", 3)))
        if int(state.get("repair_count", 0)) < max_repairs:
            return "run_repair"
        return "stop"
    return "run_qa"


def route_after_human_approval(state: TaskGraphState) -> str:
    if state.get("approval_status") == "approved":
        return "deploy_demo"
    return "stop"
