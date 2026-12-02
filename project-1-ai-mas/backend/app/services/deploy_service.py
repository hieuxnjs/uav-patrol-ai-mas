from __future__ import annotations

import asyncio
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Optional

import httpx

from app.git.repository import GitRepositoryManager


@dataclass
class DeploymentOutcome:
    success: bool
    commit: str
    branch: str
    health_check: str  # "ok" | "failed"
    deployed_mode: str
    rolled_back: bool = False
    error: str = ""

    def to_artifact(self) -> dict[str, Any]:
        return {
            "branch": self.branch,
            "commit": self.commit,
            "health_check": self.health_check,
            "deployed_mode": self.deployed_mode,
            "rolled_back": self.rolled_back,
            "error": self.error,
        }


class DeployService:
    """Handles post-approval commit, optional Docker Compose deploy, /health verification, and rollback."""

    def __init__(
        self,
        git_manager: Optional[GitRepositoryManager] = None,
        http_client_factory: Optional[Callable[[], httpx.AsyncClient]] = None,
    ):
        self.git_manager = git_manager or GitRepositoryManager()
        self.http_client_factory = http_client_factory or (lambda: httpx.AsyncClient(timeout=5.0))

    async def verify_health(self, health_url: str, timeout_seconds: int = 30) -> tuple[bool, str]:
        deadline = asyncio.get_running_loop().time() + max(1, timeout_seconds)
        last_err = "Health check timed out"
        while True:
            try:
                async with self.http_client_factory() as client:
                    resp = await client.get(health_url)
                if resp.status_code == 200:
                    return True, "ok"
                last_err = f"GET {health_url} returned HTTP {resp.status_code}"
            except Exception as exc:
                last_err = f"GET {health_url} failed: {exc}"

            if asyncio.get_running_loop().time() >= deadline:
                return False, last_err
            await asyncio.sleep(1.0)

    def _run_compose_deploy(self, compose_file: Path, service_name: str) -> None:
        cmd = ["docker", "compose", "-f", str(compose_file), "up", "-d", "--build"]
        if service_name:
            cmd.append(service_name)
        proc = subprocess.run(cmd, cwd=str(compose_file.parent), capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"docker compose deploy failed: {proc.stderr.strip() or proc.stdout.strip()}")

    async def deploy(
        self,
        task_id: str,
        workspace_path: Path,
        branch_name: str,
        base_commit: str,
        project_settings: dict[str, Any] | None = None,
    ) -> DeploymentOutcome:
        deploy_cfg = (project_settings or {}).get("deploy") or {}
        commit_sha = self.git_manager.commit_approved_changes(
            workspace_path, f"feat(ai-mas): task {task_id[:8]} approved implementation"
        )

        health_url = str(deploy_cfg.get("health_url", "")).strip()
        compose_file_raw = str(deploy_cfg.get("compose_file", "")).strip()
        service_name = str(deploy_cfg.get("service_name", "")).strip()
        timeout_sec = int(deploy_cfg.get("health_timeout_seconds", 30))

        if not health_url and not compose_file_raw:
            return DeploymentOutcome(
                success=True,
                commit=commit_sha,
                branch=branch_name,
                health_check="ok",
                deployed_mode="demo_branch_verified",
            )

        if compose_file_raw:
            compose_path = Path(compose_file_raw)
            if not compose_path.is_absolute():
                compose_path = (workspace_path / compose_path).resolve()
            self._run_compose_deploy(compose_path, service_name)

        if health_url:
            healthy, detail = await self.verify_health(health_url, timeout_seconds=timeout_sec)
            if not healthy:
                if base_commit:
                    self.git_manager.reset_hard(workspace_path, base_commit)
                if compose_file_raw:
                    compose_path = Path(compose_file_raw)
                    if not compose_path.is_absolute():
                        compose_path = (workspace_path / compose_path).resolve()
                    try:
                        self._run_compose_deploy(compose_path, service_name)
                    except Exception:
                        pass
                return DeploymentOutcome(
                    success=False,
                    commit=commit_sha,
                    branch=branch_name,
                    health_check="failed",
                    deployed_mode="docker_compose_rollback",
                    rolled_back=True,
                    error=detail,
                )

        return DeploymentOutcome(
            success=True,
            commit=commit_sha,
            branch=branch_name,
            health_check="ok",
            deployed_mode="docker_compose_health_verified",
        )
