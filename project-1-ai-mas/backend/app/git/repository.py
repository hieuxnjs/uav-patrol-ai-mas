from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from app.core.config import get_settings


class GitRepositoryError(RuntimeError):
    """Raised on git workspace or branch failures."""


class GitRepositoryManager:
    """Manages isolated task workspaces and mas/task-<id> branches."""

    def __init__(self, workspaces_root: Path | None = None):
        self.workspaces_root = (workspaces_root or get_settings().workspaces_path).resolve()
        self.workspaces_root.mkdir(parents=True, exist_ok=True)

    def _run_git(self, cwd: Path, *args: str) -> str:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise GitRepositoryError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
        return proc.stdout.strip()

    def task_workspace_path(self, task_id: str) -> Path:
        safe_id = task_id.replace("/", "_").replace("..", "_")
        return (self.workspaces_root / safe_id).resolve()

    def prepare_workspace(self, task_id: str, repo_url: str, default_branch: str) -> tuple[Path, str, str]:
        """Clone repo into isolated task workspace, create mas/task-<id> branch, and return (path, branch, base_commit)."""
        ws_path = self.task_workspace_path(task_id)
        branch_name = f"mas/task-{task_id[:12]}"

        if ws_path.exists():
            # Reuse existing workspace if already checked out on task branch
            if (ws_path / ".git").exists():
                base_commit = self._run_git(ws_path, "rev-parse", "HEAD")
                return ws_path, branch_name, base_commit
            shutil.rmtree(ws_path)

        source_path = Path(repo_url)
        if source_path.exists():
            subprocess.run(
                ["git", "clone", "--branch", default_branch, str(source_path.resolve()), str(ws_path)],
                capture_output=True,
                text=True,
                check=True,
            )
        else:
            subprocess.run(
                ["git", "clone", "--branch", default_branch, repo_url, str(ws_path)],
                capture_output=True,
                text=True,
                check=True,
            )

        self._run_git(ws_path, "config", "user.email", "ai-mas@local")
        self._run_git(ws_path, "config", "user.name", "AI MAS Bot")
        self._run_git(ws_path, "checkout", "-b", branch_name)
        base_commit = self._run_git(ws_path, "rev-parse", "HEAD")
        return ws_path, branch_name, base_commit

    def head_commit(self, ws_path: Path) -> str:
        return self._run_git(ws_path, "rev-parse", "HEAD")

    def current_diff(self, ws_path: Path) -> str:
        return self._run_git(ws_path, "diff")

    def reset_hard(self, ws_path: Path, commit: str) -> None:
        self._run_git(ws_path, "reset", "--hard", commit)
        self._run_git(ws_path, "clean", "-fd")

    def commit_approved_changes(self, ws_path: Path, message: str) -> str:
        self._run_git(ws_path, "add", "-A")
        status = self._run_git(ws_path, "status", "--porcelain")
        if not status:
            return self.head_commit(ws_path)
        self._run_git(ws_path, "commit", "-m", message)
        return self.head_commit(ws_path)
