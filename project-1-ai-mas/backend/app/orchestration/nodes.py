from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Callable

from langgraph.types import interrupt

from app.agents.architect_agent import ArchitectAgent
from app.agents.ba_agent import BAAgent
from app.agents.base import AgentSchemaError
from app.agents.developer_agent import DeveloperAgent
from app.agents.qa_agent import QAAgent
from app.core.security import redact_secrets
from app.git.patch_service import PatchApplyError, PatchScopeError, PatchService
from app.git.repository import GitRepositoryManager
from app.llm.gateway import LLMGateway
from app.llm.types import BudgetExhaustedError, LLMGatewayError
from app.models import TaskStatus
from app.orchestration.state import TaskGraphState
from app.repositories import TaskRepository
from app.sandbox.docker_runner import get_sandbox_runner
from app.sandbox.workspace import SafeWorkspaceTools
from app.services.deploy_service import DeployService


def _input_hash(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


class OrchestratorNodes:
    """LangGraph workflow nodes backed by Agents, LLMGateway, Git, Sandbox, and Persistence."""

    def __init__(
        self,
        repo_factory: Callable[[], TaskRepository],
        gateway: LLMGateway,
        git_manager: GitRepositoryManager | None = None,
        patch_service: PatchService | None = None,
        publish_event: Callable[..., Any] | None = None,
    ):
        self.repo_factory = repo_factory
        self.gateway = gateway
        self.git_manager = git_manager or GitRepositoryManager()
        self.patch_service = patch_service or PatchService()
        self.deploy_service = DeployService(git_manager=self.git_manager)
        self.publish_event = publish_event

    async def _emit(self, task_id: str, event: str, agent: str, status: str, artifact_id: str | None = None) -> None:
        if self.publish_event:
            await self.publish_event(task_id=task_id, event=event, agent=agent, status=status, artifact_id=artifact_id)

    def _sync_task_db(self, state: TaskGraphState) -> None:
        repo = self.repo_factory()
        try:
            task = repo.get(state["task_id"])
            if task:
                repo.update(
                    task,
                    status=state.get("status", task.status),
                    current_node=state.get("current_node", task.current_node),
                    repair_count=int(state.get("repair_count", task.repair_count)),
                    error_message=state.get("error_message"),
                    state_json=dict(state),
                )
        finally:
            repo.db.close()

    async def validate_input(self, state: TaskGraphState) -> TaskGraphState:
        task_id = state["task_id"]
        req = (state.get("user_request") or "").strip()
        proj = state.get("project_context") or {}
        if len(req) < 5 or not proj.get("repo_url"):
            new_state: TaskGraphState = {
                **state,
                "status": TaskStatus.FAILED.value,
                "current_node": "validate_input",
                "error_message": "Invalid task request or missing repository URL.",
            }
            self._sync_task_db(new_state)
            return new_state

        new_state = {
            **state,
            "status": TaskStatus.ANALYZING.value,
            "current_node": "validate_input",
            "repair_count": int(state.get("repair_count", 0)),
            "approval_status": state.get("approval_status", "pending"),
            "deployment_status": state.get("deployment_status", "not_started"),
        }
        self._sync_task_db(new_state)
        await self._emit(task_id, "task.validated", "Orchestrator", "success")
        return new_state

    async def run_ba(self, state: TaskGraphState) -> TaskGraphState:
        task_id = state["task_id"]
        repo = self.repo_factory()
        run_rec = repo.add_agent_run(
            task_id=task_id,
            agent_name="BA",
            status="running",
            input_hash=_input_hash(state.get("user_request")),
        )
        start = time.perf_counter()
        try:
            ba_agent = BAAgent(self.gateway)
            proj = state["project_context"]
            existing_ver = len([a for a in repo.list_artifacts(task_id) if a.type == "ba_spec"]) + 1
            ba_out, provider, model = await ba_agent.run(
                task_id=task_id,
                user_request=state["user_request"],
                project_summary=proj.get("summary", ""),
                glossary=proj.get("glossary", ""),
                constraints=state.get("constraints", {}),
                clarifications=state.get("clarifications", ""),
                artifact_version=existing_ver,
            )
            ba_dict = ba_out.model_dump()
            artifact = repo.add_artifact(task_id, "ba_spec", ba_dict, "BA")
            latency = int((time.perf_counter() - start) * 1000)
            repo.update_agent_run(
                run_rec,
                provider=provider,
                model=model,
                status="success",
                output_json=ba_dict,
                latency_ms=latency,
            )
            repo.add_audit_log("BA", "agent.completed", "artifact", artifact.id, {"version": existing_ver}, task_id)

            new_state: TaskGraphState = {
                **state,
                "ba_result": ba_dict,
                "ba_approved": False,
                "status": TaskStatus.WAITING_REQUIREMENT_CONFIRMATION.value,
                "current_node": "wait_user_ba",
                "awaiting_gate": "ba_confirm",
            }
            self._sync_task_db(new_state)
            await self._emit(task_id, "agent.completed", "BA", "success", artifact.id)
            return new_state
        except BudgetExhaustedError as exc:
            return self._fail_node(repo, run_rec, state, TaskStatus.BUDGET_EXHAUSTED, str(exc), start)
        except (AgentSchemaError, LLMGatewayError) as exc:
            return self._fail_node(repo, run_rec, state, TaskStatus.FAILED, str(exc), start)
        finally:
            repo.db.close()

    async def wait_user_ba(self, state: TaskGraphState) -> TaskGraphState:
        decision = interrupt({"gate": "ba_confirm", "ba_result": state.get("ba_result")})
        approved = bool(decision.get("approved", False))
        clarifications = str(decision.get("clarifications", "")).strip()
        updated_summary = decision.get("updated_summary")

        ba_result = dict(state.get("ba_result") or {})
        if updated_summary:
            ba_result["summary"] = updated_summary

        if not approved:
            new_state: TaskGraphState = {
                **state,
                "ba_approved": False,
                "status": TaskStatus.REJECTED.value,
                "current_node": "wait_user_ba",
                "awaiting_gate": None,
                "error_message": clarifications or "Requirements rejected by user.",
            }
        elif clarifications:
            # Re-run BA once if user supplied new clarifications
            new_state = {
                **state,
                "ba_result": ba_result,
                "ba_approved": False,
                "clarifications": clarifications,
                "status": TaskStatus.ANALYZING.value,
                "current_node": "run_ba",
                "awaiting_gate": None,
            }
        else:
            new_state = {
                **state,
                "ba_result": ba_result,
                "ba_approved": True,
                "status": TaskStatus.DESIGNING.value,
                "current_node": "run_architect",
                "awaiting_gate": None,
            }
        self._sync_task_db(new_state)
        return new_state

    async def run_architect(self, state: TaskGraphState) -> TaskGraphState:
        task_id = state["task_id"]
        repo = self.repo_factory()
        run_rec = repo.add_agent_run(
            task_id=task_id,
            agent_name="Architect",
            status="running",
            input_hash=_input_hash(state.get("ba_result")),
        )
        start = time.perf_counter()
        try:
            proj = state["project_context"]
            ws_path, branch_name, base_commit = self.git_manager.prepare_workspace(
                task_id=task_id,
                repo_url=proj["repo_url"],
                default_branch=proj.get("default_branch", "main"),
            )
            file_tree = SafeWorkspaceTools(ws_path).list_files()
            max_files = int(state.get("constraints", {}).get("max_changed_files", 5))
            ver = len([a for a in repo.list_artifacts(task_id) if a.type == "design_plan"]) + 1

            arch_agent = ArchitectAgent(self.gateway)
            arch_out, provider, model = await arch_agent.run(
                task_id=task_id,
                ba_artifact=state.get("ba_result") or {},
                project_summary=proj.get("summary", ""),
                language=proj.get("language", "java"),
                framework=proj.get("framework", "spring-boot"),
                file_tree=file_tree,
                max_changed_files=max_files,
                artifact_version=ver,
            )
            arch_dict = arch_out.model_dump()
            artifact = repo.add_artifact(task_id, "design_plan", arch_dict, "Architect")
            latency = int((time.perf_counter() - start) * 1000)
            repo.update_agent_run(
                run_rec,
                provider=provider,
                model=model,
                status="success",
                output_json=arch_dict,
                latency_ms=latency,
            )
            repo.add_audit_log("Architect", "agent.completed", "artifact", artifact.id, {"version": ver}, task_id)

            new_state: TaskGraphState = {
                **state,
                "workspace_path": str(ws_path),
                "branch_name": branch_name,
                "base_commit": base_commit,
                "architecture_result": arch_dict,
                "architecture_approved": False,
                "status": TaskStatus.WAITING_DESIGN_APPROVAL.value,
                "current_node": "wait_arch_approval",
                "awaiting_gate": "design_approve",
            }
            self._sync_task_db(new_state)
            await self._emit(task_id, "agent.completed", "Architect", "success", artifact.id)
            return new_state
        except BudgetExhaustedError as exc:
            return self._fail_node(repo, run_rec, state, TaskStatus.BUDGET_EXHAUSTED, str(exc), start)
        except Exception as exc:
            return self._fail_node(repo, run_rec, state, TaskStatus.FAILED, str(exc), start)
        finally:
            repo.db.close()

    async def wait_arch_approval(self, state: TaskGraphState) -> TaskGraphState:
        decision = interrupt({"gate": "design_approve", "architecture_result": state.get("architecture_result")})
        approved = bool(decision.get("approved", False))
        override = decision.get("allowed_files_override")
        arch_result = dict(state.get("architecture_result") or {})
        if override:
            arch_result["allowed_files"] = list(override)

        if not approved:
            new_state: TaskGraphState = {
                **state,
                "architecture_approved": False,
                "status": TaskStatus.REJECTED.value,
                "current_node": "wait_arch_approval",
                "awaiting_gate": None,
                "error_message": str(decision.get("comment") or "Design rejected by user."),
            }
        else:
            new_state = {
                **state,
                "architecture_result": arch_result,
                "architecture_approved": True,
                "status": TaskStatus.CODING.value,
                "current_node": "run_developer",
                "awaiting_gate": None,
            }
        self._sync_task_db(new_state)
        return new_state

    async def run_developer(self, state: TaskGraphState) -> TaskGraphState:
        task_id = state["task_id"]
        repo = self.repo_factory()
        run_rec = repo.add_agent_run(
            task_id=task_id,
            agent_name="Developer",
            status="running",
            input_hash=_input_hash(state.get("architecture_result")),
        )
        start = time.perf_counter()
        try:
            ws_path = Path(state["workspace_path"])
            arch = state.get("architecture_result") or {}
            max_files = int(state.get("constraints", {}).get("max_changed_files", 5))
            dev_agent = DeveloperAgent(self.gateway)
            patch_out, provider, model = await dev_agent.run(
                task_id=task_id,
                workspace_path=ws_path,
                architecture_artifact=arch,
                ba_artifact=state.get("ba_result") or {},
                max_changed_files=max_files,
            )
            return self._apply_and_record_patch(repo, run_rec, state, patch_out, provider, model, start, attempt=1)
        except BudgetExhaustedError as exc:
            return self._fail_node(repo, run_rec, state, TaskStatus.BUDGET_EXHAUSTED, str(exc), start)
        except (AgentSchemaError, LLMGatewayError) as exc:
            return self._fail_node(repo, run_rec, state, TaskStatus.FAILED, str(exc), start)
        finally:
            repo.db.close()

    async def run_repair(self, state: TaskGraphState) -> TaskGraphState:
        task_id = state["task_id"]
        max_repairs = min(3, int(state.get("constraints", {}).get("max_repair_attempts", 3)))
        current_repairs = int(state.get("repair_count", 0))
        if current_repairs >= max_repairs:
            new_state: TaskGraphState = {
                **state,
                "status": TaskStatus.FAILED.value,
                "current_node": "run_repair",
                "error_message": f"Max repair attempts ({max_repairs}) exhausted.",
            }
            self._sync_task_db(new_state)
            return new_state

        repo = self.repo_factory()
        run_rec = repo.add_agent_run(
            task_id=task_id,
            agent_name="Repair",
            status="running",
            input_hash=_input_hash(state.get("test_report") or state.get("patch_error")),
        )
        start = time.perf_counter()
        try:
            ws_path = Path(state["workspace_path"])
            arch = state.get("architecture_result") or {}
            max_files = int(state.get("constraints", {}).get("max_changed_files", 5))
            qa_report = state.get("test_report") or {
                "category": "scope_violation",
                "failure_summary": state.get("patch_error", "Patch failed to apply."),
                "failures": [],
                "repair_hint": "Ensure unified diff touches only allowed_files and matches base file lines.",
            }

            next_attempt = current_repairs + 1
            dev_agent = DeveloperAgent(self.gateway)
            patch_out, provider, model = await dev_agent.run_repair(
                task_id=task_id,
                workspace_path=ws_path,
                architecture_artifact=arch,
                qa_report=qa_report,
                current_diff=state.get("patch_diff", ""),
                repair_attempt=next_attempt,
                max_changed_files=max_files,
            )
            # Increment repair_count only after LLM repair generation succeeds (Section 6.4)
            updated_state = {**state, "repair_count": next_attempt}
            return self._apply_and_record_patch(
                repo, run_rec, updated_state, patch_out, provider, model, start, attempt=next_attempt + 1
            )
        except BudgetExhaustedError as exc:
            return self._fail_node(repo, run_rec, state, TaskStatus.BUDGET_EXHAUSTED, str(exc), start)
        except (AgentSchemaError, LLMGatewayError) as exc:
            return self._fail_node(repo, run_rec, state, TaskStatus.FAILED, str(exc), start)
        finally:
            repo.db.close()

    def _apply_and_record_patch(
        self,
        repo: TaskRepository,
        run_rec: Any,
        state: TaskGraphState,
        patch_out: Any,
        provider: str,
        model: str,
        start: float,
        attempt: int,
    ) -> TaskGraphState:
        task_id = state["task_id"]
        ws_path = Path(state["workspace_path"])
        arch = state.get("architecture_result") or {}
        max_files = int(state.get("constraints", {}).get("max_changed_files", 5))
        allowed_files = arch.get("allowed_files", [])
        forbidden_files = arch.get("forbidden_files", [])

        try:
            touched = self.patch_service.apply_patch(
                workspace_path=ws_path,
                diff_text=patch_out.patch,
                expected_base_commit=state.get("base_commit", ""),
                allowed_files=allowed_files,
                forbidden_files=forbidden_files,
                max_changed_files=max_files,
            )
            patch_rec = repo.add_patch(
                task_id=task_id,
                base_commit=state.get("base_commit", ""),
                branch_name=state.get("branch_name", ""),
                diff=patch_out.patch,
                changed_files_json=touched,
                status="applied",
                attempt=attempt,
            )
            patch_dict = patch_out.model_dump()
            artifact = repo.add_artifact(task_id, "patch_meta", patch_dict, "Developer")
            latency = int((time.perf_counter() - start) * 1000)
            repo.update_agent_run(
                run_rec,
                provider=provider,
                model=model,
                status="success",
                output_json=patch_dict,
                latency_ms=latency,
            )
            repo.add_audit_log("Developer", "patch.applied", "patch", patch_rec.id, {"files": touched}, task_id)

            new_state: TaskGraphState = {
                **state,
                "patch_ref": patch_rec.id,
                "patch_diff": patch_out.patch,
                "changed_files": touched,
                "patch_error": None,
                "status": TaskStatus.TESTING.value,
                "current_node": "run_qa",
            }
            self._sync_task_db(new_state)
            return new_state
        except (PatchScopeError, PatchApplyError) as exc:
            err_msg = str(exc)
            patch_rec = repo.add_patch(
                task_id=task_id,
                base_commit=state.get("base_commit", ""),
                branch_name=state.get("branch_name", ""),
                diff=patch_out.patch,
                changed_files_json=patch_out.changed_files,
                status="rejected",
                attempt=attempt,
            )
            latency = int((time.perf_counter() - start) * 1000)
            repo.update_agent_run(
                run_rec,
                provider=provider,
                model=model,
                status="patch_rejected",
                error_message=err_msg,
                latency_ms=latency,
            )
            repo.add_audit_log("Developer", "patch.rejected", "patch", patch_rec.id, {"error": err_msg}, task_id)

            max_repairs = min(3, int(state.get("constraints", {}).get("max_repair_attempts", 3)))
            next_status = (
                TaskStatus.REPAIRING.value
                if int(state.get("repair_count", 0)) < max_repairs
                else TaskStatus.FAILED.value
            )
            new_state = {
                **state,
                "patch_ref": patch_rec.id,
                "patch_diff": patch_out.patch,
                "patch_error": err_msg,
                "status": next_status,
                "current_node": "run_repair" if next_status == TaskStatus.REPAIRING.value else "run_developer",
                "error_message": err_msg if next_status == TaskStatus.FAILED.value else None,
            }
            self._sync_task_db(new_state)
            return new_state

    async def run_qa(self, state: TaskGraphState) -> TaskGraphState:
        task_id = state["task_id"]
        repo = self.repo_factory()
        run_rec = repo.add_agent_run(
            task_id=task_id,
            agent_name="QA",
            status="running",
            input_hash=_input_hash(state.get("patch_ref")),
        )
        start = time.perf_counter()
        try:
            qa_agent = QAAgent(self.gateway, get_sandbox_runner())
            proj = state["project_context"]
            cmd_id = state.get("constraints", {}).get("test_command_id", "auto")
            ver = len([a for a in repo.list_artifacts(task_id) if a.type == "test_report"]) + 1
            report, sandbox_res, provider, model = await qa_agent.run(
                task_id=task_id,
                workspace_path=Path(state["workspace_path"]),
                language=proj.get("language", "java"),
                requested_command_id=cmd_id,
                ba_artifact=state.get("ba_result") or {},
                patch_diff=state.get("patch_diff", ""),
                artifact_version=ver,
            )
            report_dict = report.model_dump()
            repo.add_test_run(
                task_id=task_id,
                patch_id=state.get("patch_ref"),
                command=sandbox_res.command,
                exit_code=sandbox_res.exit_code,
                stdout_ref=sandbox_res.stdout,
                stderr_ref=sandbox_res.stderr,
                result_json=report_dict,
                duration_ms=sandbox_res.duration_ms,
            )
            artifact = repo.add_artifact(task_id, "test_report", report_dict, "QA")
            latency = int((time.perf_counter() - start) * 1000)
            repo.update_agent_run(
                run_rec,
                provider=provider,
                model=model,
                status=report.status,
                output_json=report_dict,
                latency_ms=latency,
            )
            repo.add_audit_log("QA", "test.completed", "artifact", artifact.id, {"status": report.status}, task_id)

            max_repairs = min(3, int(state.get("constraints", {}).get("max_repair_attempts", 3)))
            if report.status == "passed":
                next_status = TaskStatus.WAITING_HUMAN_APPROVAL.value
                next_node = "human_approval"
                gate = "human_approval"
                err = None
            elif report.category == "environment_error":
                next_status = TaskStatus.FAILED.value
                next_node = "run_qa"
                gate = None
                err = report.failure_summary
            elif int(state.get("repair_count", 0)) < max_repairs:
                next_status = TaskStatus.REPAIRING.value
                next_node = "run_repair"
                gate = None
                err = None
            else:
                next_status = TaskStatus.FAILED.value
                next_node = "run_qa"
                gate = None
                err = f"Tests failed after {max_repairs} repair attempts: {report.failure_summary}"

            new_state: TaskGraphState = {
                **state,
                "test_report": report_dict,
                "status": next_status,
                "current_node": next_node,
                "awaiting_gate": gate,
                "error_message": err,
            }
            self._sync_task_db(new_state)
            await self._emit(task_id, "agent.completed", "QA", report.status, artifact.id)
            return new_state
        except BudgetExhaustedError as exc:
            return self._fail_node(repo, run_rec, state, TaskStatus.BUDGET_EXHAUSTED, str(exc), start)
        except (AgentSchemaError, LLMGatewayError) as exc:
            return self._fail_node(repo, run_rec, state, TaskStatus.FAILED, str(exc), start)
        finally:
            repo.db.close()

    async def human_approval(self, state: TaskGraphState) -> TaskGraphState:
        decision = interrupt(
            {
                "gate": "human_approval",
                "patch_diff": state.get("patch_diff"),
                "test_report": state.get("test_report"),
            }
        )
        approved = bool(decision.get("approved", False))
        comment = str(decision.get("comment", ""))
        if not approved:
            new_state: TaskGraphState = {
                **state,
                "approval_status": "rejected",
                "approval_comment": comment,
                "status": TaskStatus.REJECTED.value,
                "current_node": "human_approval",
                "awaiting_gate": None,
                "error_message": comment or "Patch rejected by human reviewer.",
            }
        else:
            new_state = {
                **state,
                "approval_status": "approved",
                "approval_comment": comment,
                "status": TaskStatus.DEPLOYING.value,
                "current_node": "deploy_demo",
                "awaiting_gate": None,
            }
        self._sync_task_db(new_state)
        return new_state

    async def deploy_demo(self, state: TaskGraphState) -> TaskGraphState:
        """Commits approved patch on mas/task-<id> branch and performs post-approval demo health verification."""
        task_id = state["task_id"]
        if state.get("approval_status") != "approved":
            # Fail-closed guard: never commit or deploy without explicit approval
            new_state: TaskGraphState = {
                **state,
                "deployment_status": "failed",
                "status": TaskStatus.FAILED.value,
                "error_message": "Blocked deploy_demo: human approval missing.",
            }
            self._sync_task_db(new_state)
            return new_state

        repo = self.repo_factory()
        try:
            ws_path = Path(state["workspace_path"])
            proj_settings = (state.get("project_context") or {}).get("settings_json") or {}
            outcome = await self.deploy_service.deploy(
                task_id=task_id,
                workspace_path=ws_path,
                branch_name=state.get("branch_name", ""),
                base_commit=state.get("base_commit", ""),
                project_settings=proj_settings,
            )
            deploy_artifact = outcome.to_artifact()
            artifact = repo.add_artifact(task_id, "deploy_report", deploy_artifact, "Orchestrator")

            if not outcome.success:
                repo.add_audit_log("Orchestrator", "deploy.rolled_back", "artifact", artifact.id, deploy_artifact, task_id)
                new_state = {
                    **state,
                    "deployment_status": "failed",
                    "status": TaskStatus.FAILED.value,
                    "current_node": "deploy_demo",
                    "awaiting_gate": None,
                    "error_message": f"Deploy health check failed and rolled back: {outcome.error}",
                }
                self._sync_task_db(new_state)
                await self._emit(task_id, "task.failed", "Orchestrator", "failed", artifact.id)
                return new_state

            repo.add_audit_log("Orchestrator", "deploy.completed", "artifact", artifact.id, deploy_artifact, task_id)
            new_state = {
                **state,
                "deployment_status": "success",
                "status": TaskStatus.COMPLETED.value,
                "current_node": "deploy_demo",
                "awaiting_gate": None,
            }
            self._sync_task_db(new_state)
            await self._emit(task_id, "task.completed", "Orchestrator", "success", artifact.id)
            return new_state
        except Exception as exc:
            new_state = {
                **state,
                "deployment_status": "failed",
                "status": TaskStatus.FAILED.value,
                "current_node": "deploy_demo",
                "error_message": redact_secrets(str(exc)),
            }
            self._sync_task_db(new_state)
            return new_state
        finally:
            repo.db.close()

    def _fail_node(
        self,
        repo: TaskRepository,
        run_rec: Any,
        state: TaskGraphState,
        status: TaskStatus,
        error: str,
        start: float,
    ) -> TaskGraphState:
        safe_err = redact_secrets(error)
        latency = int((time.perf_counter() - start) * 1000)
        repo.update_agent_run(run_rec, status="failed", error_message=safe_err, latency_ms=latency)
        repo.add_audit_log(
            run_rec.agent_name,
            f"agent.{status.value.lower()}",
            "task",
            state["task_id"],
            {"error": safe_err},
            state["task_id"],
        )
        new_state: TaskGraphState = {
            **state,
            "status": status.value,
            "error_message": safe_err,
            "awaiting_gate": None,
        }
        self._sync_task_db(new_state)
        return new_state
