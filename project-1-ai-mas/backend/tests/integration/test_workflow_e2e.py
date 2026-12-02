from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.core.database import Base, get_db
from app.git.repository import GitRepositoryManager
from app.llm.cache import LLMCache
from app.llm.gateway import LLMGateway
from app.llm.providers.base import BaseLLMProvider
from app.llm.types import LLMRequest, LLMResponse
from app.main import create_app
from app.models import TaskStatus
from app.orchestration.nodes import OrchestratorNodes
from app.repositories import TaskRepository
from app.services import task_service as task_service_module


def _create_python_sample_repo(repo_dir: Path) -> Path:
    repo_dir.mkdir(parents=True, exist_ok=True)
    (repo_dir / "calc.py").write_text(
        "def divide(a: int, b: int) -> float:\n    return a / b\n",
        encoding="utf-8",
    )
    (repo_dir / "test_calc.py").write_text(
        "from calc import divide\n\n"
        "def test_divide_normal():\n"
        "    assert divide(10, 2) == 5.0\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "init", "-b", "main"], cwd=str(repo_dir), check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "ci@ai-mas.local"], cwd=str(repo_dir), check=True)
    subprocess.run(["git", "config", "user.name", "CI"], cwd=str(repo_dir), check=True)
    subprocess.run(["git", "add", "-A"], cwd=str(repo_dir), check=True)
    subprocess.run(["git", "commit", "-m", "init python repo"], cwd=str(repo_dir), check=True, capture_output=True)
    return repo_dir


class ScriptedLLMProvider(BaseLLMProvider):
    name = "gemini"

    def __init__(self, scenario: str):
        self.scenario = scenario
        self.repair_calls = 0

    def is_configured(self) -> bool:
        return True

    async def generate(self, request: LLMRequest, model: str, timeout_seconds: int) -> LLMResponse:
        agent = request.agent_name

        if agent == "BA":
            payload = {
                "summary": "Raise ValueError when dividing by zero",
                "user_stories": [{"id": "US-01", "actor": "User", "action": "Handle zero divisor", "value": "Clear error"}],
                "acceptance_criteria": [{"id": "AC-01", "given": "b=0", "when": "divide(10, 0)", "then": "Raises ValueError"}],
                "assumptions": [],
                "open_questions": ["Should message be 'division by zero'?"] if self.scenario == "clarify" else [],
                "out_of_scope": [],
            }
        elif agent == "Architect":
            payload = {
                "design_summary": "Add b == 0 guard in calc.py and unit test in test_calc.py",
                "impacted_components": ["calc"],
                "allowed_files": ["calc.py", "test_calc.py"],
                "forbidden_files": [".env"],
                "api_changes": [],
                "data_changes": [],
                "implementation_steps": ["Check if b == 0 and raise ValueError", "Add test_divide_by_zero"],
                "test_plan": ["test_divide_by_zero"],
                "risks": [],
            }
        elif agent == "Developer":
            if self.scenario in ("repair_success", "repair_exhausted"):
                # Broken patch that triggers failing test
                patch = (
                    "--- a/calc.py\n"
                    "+++ b/calc.py\n"
                    "@@ -1,2 +1,4 @@\n"
                    " def divide(a: int, b: int) -> float:\n"
                    "+    if b == 0:\n"
                    "+        return 0.0\n"
                    "     return a / b\n"
                    "--- a/test_calc.py\n"
                    "+++ b/test_calc.py\n"
                    "@@ -1,4 +1,9 @@\n"
                    "+import pytest\n"
                    " from calc import divide\n"
                    " \n"
                    " def test_divide_normal():\n"
                    "     assert divide(10, 2) == 5.0\n"
                    "+\n"
                    "+def test_divide_by_zero():\n"
                    "+    with pytest.raises(ValueError):\n"
                    "+        divide(10, 0)\n"
                )
            else:
                patch = (
                    "--- a/calc.py\n"
                    "+++ b/calc.py\n"
                    "@@ -1,2 +1,4 @@\n"
                    " def divide(a: int, b: int) -> float:\n"
                    "+    if b == 0:\n"
                    "+        raise ValueError('division by zero')\n"
                    "     return a / b\n"
                    "--- a/test_calc.py\n"
                    "+++ b/test_calc.py\n"
                    "@@ -1,4 +1,9 @@\n"
                    "+import pytest\n"
                    " from calc import divide\n"
                    " \n"
                    " def test_divide_normal():\n"
                    "     assert divide(10, 2) == 5.0\n"
                    "+\n"
                    "+def test_divide_by_zero():\n"
                    "+    with pytest.raises(ValueError):\n"
                    "+        divide(10, 0)\n"
                )
            payload = {
                "patch": patch,
                "changed_files": ["calc.py", "test_calc.py"],
                "summary": "Add zero check and test",
                "assumptions": [],
                "commands_to_test": ["pytest"],
            }
        elif agent == "Repair":
            self.repair_calls += 1
            if self.scenario == "repair_success":
                patch = (
                    "--- a/calc.py\n"
                    "+++ b/calc.py\n"
                    "@@ -1,2 +1,4 @@\n"
                    " def divide(a: int, b: int) -> float:\n"
                    "+    if b == 0:\n"
                    "+        raise ValueError('division by zero')\n"
                    "     return a / b\n"
                    "--- a/test_calc.py\n"
                    "+++ b/test_calc.py\n"
                    "@@ -1,4 +1,9 @@\n"
                    "+import pytest\n"
                    " from calc import divide\n"
                    " \n"
                    " def test_divide_normal():\n"
                    "     assert divide(10, 2) == 5.0\n"
                    "+\n"
                    "+def test_divide_by_zero():\n"
                    "+    with pytest.raises(ValueError):\n"
                    "+        divide(10, 0)\n"
                )
            else:
                patch = (
                    "--- a/calc.py\n"
                    "+++ b/calc.py\n"
                    "@@ -1,2 +1,4 @@\n"
                    " def divide(a: int, b: int) -> float:\n"
                    "+    if b == 0:\n"
                    "+        return -1.0\n"
                    "     return a / b\n"
                    "--- a/test_calc.py\n"
                    "+++ b/test_calc.py\n"
                    "@@ -1,4 +1,9 @@\n"
                    "+import pytest\n"
                    " from calc import divide\n"
                    " \n"
                    " def test_divide_normal():\n"
                    "     assert divide(10, 2) == 5.0\n"
                    "+\n"
                    "+def test_divide_by_zero():\n"
                    "+    with pytest.raises(ValueError):\n"
                    "+        divide(10, 0)\n"
                )
            payload = {
                "patch": patch,
                "changed_files": ["calc.py", "test_calc.py"],
                "summary": f"Repair attempt {self.repair_calls}",
                "assumptions": [],
                "commands_to_test": ["pytest"],
            }
        elif agent == "QA":
            payload = {
                "category": "test_failure",
                "failure_summary": "test_divide_by_zero failed: did not raise ValueError",
                "uncovered_criteria": ["AC-01"],
                "repair_hint": "Raise ValueError when b == 0 instead of returning a float.",
            }
        else:
            payload = {}

        return LLMResponse(
            content=json.dumps(payload),
            provider="gemini",
            model="gemini-test-free",
            prompt_tokens=120,
            completion_tokens=80,
            total_tokens=200,
            latency_ms=5,
        )


def _setup_env(tmp_path: Path, monkeypatch, scenario: str):
    get_settings.cache_clear()
    monkeypatch.setenv("SANDBOX_MODE", "local")
    monkeypatch.setenv("WORKSPACES_ROOT", str(tmp_path / "workspaces"))
    monkeypatch.setenv("GEMINI_API_KEY", "test-secret-do-not-leak")
    get_settings.cache_clear()

    tmp_path.mkdir(parents=True, exist_ok=True)
    db_path = tmp_path / "test.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)

    provider = ScriptedLLMProvider(scenario)

    def usage_recorder(req, resp, status):
        s = TestingSession()
        try:
            TaskRepository(s).add_llm_usage(
                task_id=req.task_id,
                agent_name=req.agent_name,
                provider=resp.provider,
                model=resp.model,
                input_tokens=resp.prompt_tokens,
                output_tokens=resp.completion_tokens,
                total_tokens=resp.total_tokens,
                latency_ms=resp.latency_ms,
                status=status,
                retry_count=resp.retry_count,
            )
        finally:
            s.close()

    def usage_counter(task_id):
        s = TestingSession()
        try:
            repo = TaskRepository(s)
            c, t = repo.task_usage_totals(task_id)
            return c, t, repo.daily_usage_tokens()
        finally:
            s.close()

    gateway = LLMGateway(
        cache=LLMCache(),
        providers={"gemini": provider},
        usage_recorder=usage_recorder,
        usage_counter=usage_counter,
    )
    runtime = task_service_module.OrchestratorRuntime(
        gateway=gateway,
        repo_factory=lambda: TaskRepository(TestingSession()),
    )
    runtime.nodes.git_manager = GitRepositoryManager(tmp_path / "workspaces")
    monkeypatch.setattr(task_service_module, "_runtime", runtime)

    app = create_app()

    def override_get_db():
        s = TestingSession()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), runtime, TestingSession


@pytest.mark.asyncio
async def test_e2e_happy_path_and_reject_and_repair(tmp_path: Path, monkeypatch):
    repo_dir = _create_python_sample_repo(tmp_path / "sample_repo")
    client, runtime, TestingSession = _setup_env(tmp_path, monkeypatch, scenario="happy")

    # Register & Login
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "owner@example.com", "password": "password123", "full_name": "Owner", "role": "reviewer"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create Project
    proj_resp = client.post(
        "/api/v1/projects",
        headers=headers,
        json={
            "name": "Calc Python",
            "repo_url": str(repo_dir),
            "default_branch": "main",
            "language": "python",
            "framework": "pytest",
            "summary": "Calculator module",
        },
    )
    assert proj_resp.status_code == 201
    project_id = proj_resp.json()["id"]

    # Create Task (without async bg so we drive start_task deterministically in test)
    from app.schemas.task import TaskCreate, TaskConstraints
    from app.repositories import UserRepository

    db = TestingSession()
    user = UserRepository(db).get_by_email("owner@example.com")
    svc = task_service_module.TaskService(db, runtime=runtime)
    task = svc.create_task(
        project_id,
        user,
        TaskCreate(
            title="Handle zero divisor",
            description="Raise ValueError when b is 0 in divide(a, b).",
            constraints=TaskConstraints(max_changed_files=4, max_repair_attempts=3, test_command_id="pytest"),
        ),
        run_async=False,
    )
    initial_state = task.state_json
    db.close()

    # Step 1: Start -> pauses at BA confirmation
    await runtime.start_task(initial_state)
    t1 = client.get(f"/api/v1/tasks/{task.id}", headers=headers).json()
    assert t1["status"] == TaskStatus.WAITING_REQUIREMENT_CONFIRMATION.value

    # Step 2: Confirm Requirements -> Architect -> pauses at Design Approval
    r_ba = client.post(
        f"/api/v1/tasks/{task.id}/confirm-requirements",
        headers=headers,
        json={"approved": True, "clarifications": ""},
    )
    assert r_ba.status_code == 200
    assert r_ba.json()["status"] == TaskStatus.WAITING_DESIGN_APPROVAL.value

    # Step 3: Approve Design -> Developer -> QA (real pytest) -> pauses at Human Approval
    r_arch = client.post(
        f"/api/v1/tasks/{task.id}/approve-design",
        headers=headers,
        json={"approved": True, "comment": "LGTM"},
    )
    assert r_arch.status_code == 200
    assert r_arch.json()["status"] == TaskStatus.WAITING_HUMAN_APPROVAL.value

    # Verify diff, test-runs, usage, and no leaked secret
    diffs = client.get(f"/api/v1/tasks/{task.id}/diff", headers=headers).json()
    assert len(diffs) == 1
    assert diffs[0]["status"] == "applied"
    test_runs = client.get(f"/api/v1/tasks/{task.id}/test-runs", headers=headers).json()
    assert len(test_runs) == 1
    assert test_runs[0]["exit_code"] == 0

    usage = client.get(f"/api/v1/tasks/{task.id}/usage", headers=headers).json()
    assert usage["total_calls"] >= 3
    assert "test-secret-do-not-leak" not in json.dumps(usage)

    # Step 4: Human Approve -> Deploy Demo -> COMPLETED + commit created on branch
    r_app = client.post(
        f"/api/v1/tasks/{task.id}/approve",
        headers=headers,
        json={"comment": "Ship demo"},
    )
    assert r_app.status_code == 200
    assert r_app.json()["status"] == TaskStatus.COMPLETED.value

    ws_path = tmp_path / "workspaces" / task.id
    log_out = subprocess.run(
        ["git", "log", "-1", "--pretty=%s"], cwd=str(ws_path), capture_output=True, text=True, check=True
    ).stdout
    assert "approved implementation" in log_out


@pytest.mark.asyncio
async def test_e2e_repair_loop_succeeds_and_max_3_fails_closed(tmp_path: Path, monkeypatch):
    # Test A: Repair loop fixes failing test on attempt 1
    repo_a = _create_python_sample_repo(tmp_path / "repo_a")
    client_a, runtime_a, SessionA = _setup_env(tmp_path / "env_a", monkeypatch, scenario="repair_success")
    reg_a = client_a.post(
        "/api/v1/auth/register",
        json={"email": "a@example.com", "password": "password123", "full_name": "A", "role": "reviewer"},
    )
    headers_a = {"Authorization": f"Bearer {reg_a.json()['access_token']}"}
    p_a = client_a.post(
        "/api/v1/projects",
        headers=headers_a,
        json={"name": "CalcA", "repo_url": str(repo_a), "default_branch": "main", "language": "python", "framework": "pytest"},
    ).json()

    from app.repositories import UserRepository
    from app.schemas.task import TaskConstraints, TaskCreate

    db = SessionA()
    user_a = UserRepository(db).get_by_email("a@example.com")
    task_a = task_service_module.TaskService(db, runtime=runtime_a).create_task(
        p_a["id"],
        user_a,
        TaskCreate(
            title="Zero check",
            description="Raise ValueError on zero",
            constraints=TaskConstraints(max_changed_files=4, max_repair_attempts=3, test_command_id="pytest"),
        ),
        run_async=False,
    )
    state_a = task_a.state_json
    db.close()

    await runtime_a.start_task(state_a)
    client_a.post(f"/api/v1/tasks/{task_a.id}/confirm-requirements", headers=headers_a, json={"approved": True, "clarifications": ""})
    r_dev = client_a.post(f"/api/v1/tasks/{task_a.id}/approve-design", headers=headers_a, json={"approved": True, "comment": ""})
    assert r_dev.json()["status"] == TaskStatus.WAITING_HUMAN_APPROVAL.value
    assert r_dev.json()["repair_count"] == 1

    # Reject instead of approve -> status REJECTED, never deploys
    r_rej = client_a.post(f"/api/v1/tasks/{task_a.id}/reject", headers=headers_a, json={"comment": "Needs refactor"})
    assert r_rej.json()["status"] == TaskStatus.REJECTED.value

    # Test B: Repair loop exhausted after 3 attempts -> FAILED
    repo_b = _create_python_sample_repo(tmp_path / "repo_b")
    client_b, runtime_b, SessionB = _setup_env(tmp_path / "env_b", monkeypatch, scenario="repair_exhausted")
    reg_b = client_b.post(
        "/api/v1/auth/register",
        json={"email": "b@example.com", "password": "password123", "full_name": "B", "role": "reviewer"},
    )
    headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}
    p_b = client_b.post(
        "/api/v1/projects",
        headers=headers_b,
        json={"name": "CalcB", "repo_url": str(repo_b), "default_branch": "main", "language": "python", "framework": "pytest"},
    ).json()

    db_b = SessionB()
    user_b = UserRepository(db_b).get_by_email("b@example.com")
    task_b = task_service_module.TaskService(db_b, runtime=runtime_b).create_task(
        p_b["id"],
        user_b,
        TaskCreate(
            title="Zero check fail",
            description="Raise ValueError on zero",
            constraints=TaskConstraints(max_changed_files=4, max_repair_attempts=3, test_command_id="pytest"),
        ),
        run_async=False,
    )
    state_b = task_b.state_json
    db_b.close()

    await runtime_b.start_task(state_b)
    client_b.post(f"/api/v1/tasks/{task_b.id}/confirm-requirements", headers=headers_b, json={"approved": True, "clarifications": ""})
    r_fail = client_b.post(f"/api/v1/tasks/{task_b.id}/approve-design", headers=headers_b, json={"approved": True, "comment": ""})
    assert r_fail.json()["status"] == TaskStatus.FAILED.value
    assert r_fail.json()["repair_count"] == 3
