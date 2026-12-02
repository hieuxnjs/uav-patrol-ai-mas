from __future__ import annotations

import asyncio
import logging
from typing import Any, Callable, Optional

from fastapi import HTTPException, status
from langgraph.checkpoint.memory import MemorySaver
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.llm.gateway import LLMGateway
from app.llm.types import LLMRequest, LLMResponse
from app.models import Task, TaskStatus, User
from app.observability.events import event_bus
from app.orchestration.graph import build_task_graph, make_resume_command, make_thread_config
from app.orchestration.nodes import OrchestratorNodes
from app.orchestration.state import TaskGraphState
from app.repositories import ProjectRepository, TaskRepository
from app.schemas.task import (
    ApprovalDecisionRequest,
    ApproveDesignRequest,
    ConfirmRequirementsRequest,
    TaskCreate,
    TaskUsageSummaryOut,
    LLMUsageOut,
)

logger = logging.getLogger(__name__)


def _default_usage_recorder(req: LLMRequest, resp: LLMResponse, call_status: str) -> None:
    db = SessionLocal()
    try:
        repo = TaskRepository(db)
        repo.add_llm_usage(
            task_id=req.task_id,
            agent_name=req.agent_name,
            provider=resp.provider,
            model=resp.model,
            input_tokens=resp.prompt_tokens,
            output_tokens=resp.completion_tokens,
            total_tokens=resp.total_tokens,
            latency_ms=resp.latency_ms,
            status=call_status,
            retry_count=resp.retry_count,
        )
    finally:
        db.close()


def _default_usage_counter(task_id: str) -> tuple[int, int, int]:
    db = SessionLocal()
    try:
        repo = TaskRepository(db)
        task_calls, task_tokens = repo.task_usage_totals(task_id)
        daily_tokens = repo.daily_usage_tokens()
        return task_calls, task_tokens, daily_tokens
    finally:
        db.close()


class OrchestratorRuntime:
    """Holds shared LangGraph instance, checkpointer, and LLMGateway."""

    def __init__(
        self,
        gateway: Optional[LLMGateway] = None,
        repo_factory: Optional[Callable[[], TaskRepository]] = None,
    ):
        self.checkpointer = MemorySaver()
        self.repo_factory = repo_factory or (lambda: TaskRepository(SessionLocal()))
        self.gateway = gateway or LLMGateway(
            usage_recorder=_default_usage_recorder,
            usage_counter=_default_usage_counter,
        )
        self.nodes = OrchestratorNodes(
            repo_factory=self.repo_factory,
            gateway=self.gateway,
            publish_event=event_bus.publish,
        )
        self.graph = build_task_graph(self.nodes, checkpointer=self.checkpointer)
        self._bg_tasks: dict[str, asyncio.Task[Any]] = {}

    async def start_task(self, initial_state: TaskGraphState) -> dict[str, Any]:
        config = make_thread_config(initial_state["task_id"])
        return await self.graph.ainvoke(initial_state, config=config)

    async def resume_task(self, task_id: str, resume_payload: dict[str, Any], persisted_state: dict[str, Any]) -> dict[str, Any]:
        config = make_thread_config(task_id)
        snap = self.graph.get_state(config)
        if not snap or not snap.next:
            # Rehydrate checkpoint after process restart from persisted Task.state_json
            gate = persisted_state.get("awaiting_gate")
            as_node = {
                "ba_confirm": "run_ba",
                "design_approve": "run_architect",
                "human_approval": "run_qa",
            }.get(gate or "")
            if as_node:
                self.graph.update_state(config, persisted_state, as_node=as_node)
        return await self.graph.ainvoke(make_resume_command(resume_payload), config=config)

    def schedule_start(self, initial_state: TaskGraphState) -> None:
        task_id = initial_state["task_id"]

        async def _runner() -> None:
            try:
                await self.start_task(initial_state)
            except Exception as exc:
                logger.exception("Workflow execution error for task %s: %s", task_id, exc)

        self._bg_tasks[task_id] = asyncio.create_task(_runner())


_runtime = OrchestratorRuntime()


def get_runtime() -> OrchestratorRuntime:
    return _runtime


class TaskService:
    def __init__(self, db: Session, runtime: Optional[OrchestratorRuntime] = None):
        self.db = db
        self.projects = ProjectRepository(db)
        self.tasks = TaskRepository(db)
        self.runtime = runtime or get_runtime()

    def create_task(self, project_id: str, user: User, payload: TaskCreate, run_async: bool = True) -> Task:
        project = self.projects.get(project_id)
        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")

        constraints_dict = payload.constraints.model_dump()
        task = self.tasks.create(
            project_id=project.id,
            created_by=user.id,
            title=payload.title,
            request=payload.description,
            constraints_json=constraints_dict,
            status=TaskStatus.DRAFT.value,
            current_node="validate_input",
            repair_count=0,
        )
        self.tasks.add_audit_log(
            user.email,
            "task.created",
            "task",
            task.id,
            {"project_id": project.id, "title": task.title},
            task_id=task.id,
        )

        initial_state: TaskGraphState = {
            "task_id": task.id,
            "project_id": project.id,
            "user_request": task.request,
            "project_context": {
                "name": project.name,
                "repo_url": project.repo_url,
                "default_branch": project.default_branch,
                "language": project.language,
                "framework": project.framework,
                "summary": project.summary,
                "glossary": project.glossary,
                "settings_json": project.settings_json or {},
            },
            "constraints": constraints_dict,
            "repair_count": 0,
            "approval_status": "pending",
            "deployment_status": "not_started",
            "status": TaskStatus.DRAFT.value,
            "current_node": "validate_input",
        }
        self.tasks.update(task, state_json=dict(initial_state))
        if run_async:
            self.runtime.schedule_start(initial_state)
        return task

    def get_task(self, task_id: str) -> Task:
        task = self.tasks.get(task_id)
        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found.")
        return task

    def list_project_tasks(self, project_id: str) -> list[Task]:
        return self.tasks.list_by_project(project_id)

    async def confirm_requirements(
        self, task_id: str, user: User, payload: ConfirmRequirementsRequest
    ) -> Task:
        task = self.get_task(task_id)
        if task.status != TaskStatus.WAITING_REQUIREMENT_CONFIRMATION.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Task is in status {task.status}, not awaiting requirement confirmation.",
            )
        ba_art = self.tasks.latest_artifact(task_id, "ba_spec")
        self.tasks.add_approval(
            task_id=task_id,
            reviewer_id=user.id,
            gate="ba_confirm",
            artifact_version=ba_art.version if ba_art else 1,
            decision="approved" if payload.approved else "rejected",
            comment=payload.clarifications,
        )
        self.tasks.add_audit_log(
            user.email,
            "requirements.confirmed" if payload.approved else "requirements.rejected",
            "task",
            task_id,
            {"clarifications": payload.clarifications},
            task_id=task_id,
        )
        await self.runtime.resume_task(
            task_id,
            {
                "approved": payload.approved,
                "clarifications": payload.clarifications,
                "updated_summary": payload.updated_summary,
            },
            task.state_json,
        )
        self.db.expire_all()
        return self.get_task(task_id)

    async def approve_design(self, task_id: str, user: User, payload: ApproveDesignRequest) -> Task:
        task = self.get_task(task_id)
        if task.status != TaskStatus.WAITING_DESIGN_APPROVAL.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Task is in status {task.status}, not awaiting design approval.",
            )
        arch_art = self.tasks.latest_artifact(task_id, "design_plan")
        self.tasks.add_approval(
            task_id=task_id,
            reviewer_id=user.id,
            gate="design_approve",
            artifact_version=arch_art.version if arch_art else 1,
            decision="approved" if payload.approved else "rejected",
            comment=payload.comment,
        )
        self.tasks.add_audit_log(
            user.email,
            "design.approved" if payload.approved else "design.rejected",
            "task",
            task_id,
            {"comment": payload.comment},
            task_id=task_id,
        )
        await self.runtime.resume_task(
            task_id,
            {
                "approved": payload.approved,
                "comment": payload.comment,
                "allowed_files_override": payload.allowed_files_override,
            },
            task.state_json,
        )
        self.db.expire_all()
        return self.get_task(task_id)

    async def approve_patch(self, task_id: str, user: User, payload: ApprovalDecisionRequest) -> Task:
        if user.role not in ("reviewer", "admin", "user"):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions.")
        task = self.get_task(task_id)
        if task.status != TaskStatus.WAITING_HUMAN_APPROVAL.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Task is in status {task.status}, not awaiting human approval.",
            )
        patch = self.tasks.latest_patch(task_id)
        self.tasks.add_approval(
            task_id=task_id,
            reviewer_id=user.id,
            gate="human_approval",
            artifact_version=patch.attempt if patch else 1,
            decision="approved",
            comment=payload.comment,
        )
        self.tasks.add_audit_log(
            user.email,
            "patch.approved",
            "task",
            task_id,
            {"comment": payload.comment},
            task_id=task_id,
        )
        await self.runtime.resume_task(
            task_id,
            {"approved": True, "comment": payload.comment},
            task.state_json,
        )
        self.db.expire_all()
        return self.get_task(task_id)

    async def reject_task(self, task_id: str, user: User, payload: ApprovalDecisionRequest) -> Task:
        task = self.get_task(task_id)
        gate_map = {
            TaskStatus.WAITING_REQUIREMENT_CONFIRMATION.value: "ba_confirm",
            TaskStatus.WAITING_DESIGN_APPROVAL.value: "design_approve",
            TaskStatus.WAITING_HUMAN_APPROVAL.value: "human_approval",
        }
        gate = gate_map.get(task.status)
        if not gate:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Task in status {task.status} cannot be rejected at an approval gate.",
            )
        self.tasks.add_approval(
            task_id=task_id,
            reviewer_id=user.id,
            gate=gate,
            artifact_version=1,
            decision="rejected",
            comment=payload.comment,
        )
        self.tasks.add_audit_log(
            user.email,
            "task.rejected",
            "task",
            task_id,
            {"gate": gate, "comment": payload.comment},
            task_id=task_id,
        )
        await self.runtime.resume_task(
            task_id,
            {"approved": False, "comment": payload.comment, "clarifications": payload.comment},
            task.state_json,
        )
        self.db.expire_all()
        return self.get_task(task_id)

    def get_usage_summary(self, task_id: str) -> TaskUsageSummaryOut:
        self.get_task(task_id)
        settings = get_settings()
        records = self.tasks.list_llm_usage(task_id)
        return TaskUsageSummaryOut(
            task_id=task_id,
            total_calls=len(records),
            total_input_tokens=sum(r.input_tokens for r in records),
            total_output_tokens=sum(r.output_tokens for r in records),
            total_tokens=sum(r.total_tokens for r in records),
            max_calls_budget=settings.task_max_llm_calls,
            max_tokens_budget=settings.task_max_total_tokens,
            records=[LLMUsageOut.model_validate(r) for r in records],
        )
