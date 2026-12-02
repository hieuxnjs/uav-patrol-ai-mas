from __future__ import annotations

import subprocess
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.git.repository import GitRepositoryManager
from app.llm.providers.openai_compat import GitHubModelsProvider
from app.llm.router import ModelRouter
from app.main import create_app
from app.sandbox.command_policy import CommandPolicy
from app.sandbox.docker_runner import DockerSandboxRunner
from app.schemas.architecture import ArchitectureOutput
from app.services.deploy_service import DeployService
from app.services.design_system_service import DesignSystemService


def test_github_models_provider_and_router(monkeypatch):
    get_settings.cache_clear()
    monkeypatch.setenv("GITHUB_MODELS_TOKEN", "ghp_test_token")
    get_settings.cache_clear()

    provider = GitHubModelsProvider()
    assert provider.is_configured() is True

    router = ModelRouter()
    arch_providers = [t.provider for t in router.resolve("architect")]
    dev_providers = [t.provider for t in router.resolve("developer")]
    assert "github" in arch_providers
    assert "github" in dev_providers


def test_design_system_service_token_gating_and_preset():
    # Backend Java task must NOT trigger FE skills
    assert (
        DesignSystemService.is_frontend_task(
            language="java",
            framework="spring-boot",
            text="Add geofence violation alert rule in MissionService",
            file_tree=["pom.xml", "src/main/java/com/uav/MissionService.java"],
        )
        is False
    )

    # React / UI task triggers FE skills and deterministic preset
    assert (
        DesignSystemService.is_frontend_task(
            language="typescript",
            framework="react",
            text="Build Live Monitoring page for UAV Patrol",
            file_tree=["package.json", "src/pages/LiveMonitoringPage.tsx"],
        )
        is True
    )

    body = DesignSystemService.load_skill_body("ui-ux-pro-max")
    assert body
    assert not body.startswith("---")

    preset = DesignSystemService.resolve_preset("Build Live Monitoring page with video and map")
    assert preset["page"] == "LiveMonitoring"
    assert "LiveVideoPanel" in preset["components"]
    assert "leaflet" in preset["libraries"]

    filtered = DesignSystemService.filter_file_tree(
        ["node_modules/react/index.js", "package-lock.json", "package.json", "src/pages/App.tsx"],
        is_frontend=True,
    )
    assert filtered == ["src/pages/App.tsx", "package.json"]


def test_architecture_output_accepts_optional_ui_spec():
    out = ArchitectureOutput.model_validate(
        {
            "task_id": "t1",
            "agent_name": "Architect",
            "model_id": "github/gpt-4o-mini",
            "design_summary": "Live monitoring page layout",
            "allowed_files": ["src/pages/LiveMonitoringPage.tsx"],
            "implementation_steps": ["Create page"],
            "test_plan": ["npm run build"],
            "ui_spec": DesignSystemService.resolve_preset("live monitoring"),
        }
    )
    assert out.ui_spec is not None
    assert out.ui_spec.page == "LiveMonitoring"


def test_node_sandbox_command_policy_and_maven_m2_mount(tmp_path: Path, monkeypatch):
    assert CommandPolicy.infer_command_id("typescript", "auto") == "frontend_build"
    node_cmd = CommandPolicy.resolve("playwright_smoke")
    assert node_cmd.runtime == "node"

    m2_dir = tmp_path / "m2"
    m2_dir.mkdir()
    get_settings.cache_clear()
    monkeypatch.setenv("SANDBOX_MAVEN_M2_CACHE", str(m2_dir))
    get_settings.cache_clear()

    runner = DockerSandboxRunner()
    node_argv = runner.build_docker_argv(tmp_path, node_cmd)
    assert "ai-mas-sandbox-node:latest" in node_argv
    assert "--network=none" in node_argv

    java_cmd = CommandPolicy.resolve("maven_test")
    java_argv = runner.build_docker_argv(tmp_path, java_cmd)
    assert any(f"{m2_dir.resolve()}:/home/sandbox/.m2:ro" == arg for arg in java_argv)


@pytest.mark.asyncio
async def test_deploy_service_health_check_and_rollback(tmp_path: Path):
    repo_dir = tmp_path / "target_repo"
    repo_dir.mkdir()
    (repo_dir / "app.txt").write_text("v1\n", encoding="utf-8")
    subprocess.run(["git", "init", "-b", "main"], cwd=str(repo_dir), check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "ci@local"], cwd=str(repo_dir), check=True)
    subprocess.run(["git", "config", "user.name", "CI"], cwd=str(repo_dir), check=True)
    subprocess.run(["git", "add", "-A"], cwd=str(repo_dir), check=True)
    subprocess.run(["git", "commit", "-m", "v1"], cwd=str(repo_dir), check=True, capture_output=True)

    git_mgr = GitRepositoryManager(tmp_path / "ws")
    ws_path, branch, base_commit = git_mgr.prepare_workspace("task-deploy-1", str(repo_dir), "main")
    (ws_path / "app.txt").write_text("v2-broken\n", encoding="utf-8")

    # Simulate failing /health endpoint (503)
    transport = httpx.MockTransport(lambda request: httpx.Response(503, json={"status": "down"}))
    deploy_svc = DeployService(
        git_manager=git_mgr,
        http_client_factory=lambda: httpx.AsyncClient(transport=transport),
    )

    outcome = await deploy_svc.deploy(
        task_id="task-deploy-1",
        workspace_path=ws_path,
        branch_name=branch,
        base_commit=base_commit,
        project_settings={"deploy": {"health_url": "http://localhost:8080/health", "health_timeout_seconds": 1}},
    )
    assert outcome.success is False
    assert outcome.health_check == "failed"
    assert outcome.rolled_back is True
    assert git_mgr.head_commit(ws_path) == base_commit
    assert (ws_path / "app.txt").read_text(encoding="utf-8") == "v1\n"


def test_mas_v1_route_alias_registered():
    app = create_app()
    paths = set(app.openapi()["paths"].keys())
    assert "/api/v1/tasks/{task_id}" in paths
    assert "/mas/v1/tasks/{task_id}" in paths
    assert "/mas/v1/tasks/{task_id}/approve" in paths
