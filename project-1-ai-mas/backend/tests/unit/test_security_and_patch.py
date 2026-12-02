from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from app.core.security import redact_secrets
from app.git.patch_service import PatchApplyError, PatchScopeError, PatchService
from app.sandbox.command_policy import CommandPolicy, CommandPolicyError
from app.sandbox.docker_runner import DockerSandboxRunner
from app.sandbox.workspace import SafeWorkspaceTools, WorkspaceSecurityError, resolve_safe_path


def _init_git_repo(repo_dir: Path) -> str:
    repo_dir.mkdir(parents=True, exist_ok=True)
    (repo_dir / "src").mkdir(exist_ok=True)
    (repo_dir / "src/app.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    (repo_dir / ".env").write_text("SECRET=topsecret\n", encoding="utf-8")
    subprocess.run(["git", "init", "-b", "main"], cwd=str(repo_dir), check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@t.local"], cwd=str(repo_dir), check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=str(repo_dir), check=True)
    subprocess.run(["git", "add", "src/app.py"], cwd=str(repo_dir), check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=str(repo_dir), check=True, capture_output=True)
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=str(repo_dir), capture_output=True, text=True, check=True
    ).stdout.strip()


def test_workspace_blocks_path_traversal_and_secrets(tmp_path: Path):
    ws = tmp_path / "ws"
    ws.mkdir()
    (ws / ".env").write_text("API_KEY=123", encoding="utf-8")
    (ws / "main.py").write_text("print('ok')\n", encoding="utf-8")

    with pytest.raises(WorkspaceSecurityError):
        resolve_safe_path(ws, "../../etc/passwd")

    with pytest.raises(WorkspaceSecurityError):
        resolve_safe_path(ws, "/etc/passwd")

    with pytest.raises(WorkspaceSecurityError):
        resolve_safe_path(ws, ".env")

    with pytest.raises(WorkspaceSecurityError):
        resolve_safe_path(ws, "keys/server.pem", allow_missing=True)

    tools = SafeWorkspaceTools(ws)
    files = tools.list_files()
    assert "main.py" in files
    assert ".env" not in files


def test_command_policy_allowlist():
    cmd = CommandPolicy.resolve("maven_test")
    assert cmd.runtime == "java"

    with pytest.raises(CommandPolicyError):
        CommandPolicy.resolve("rm -rf /")

    with pytest.raises(CommandPolicyError):
        CommandPolicy.resolve("curl http://evil.example")


def test_docker_sandbox_argv_has_mandatory_security_flags(tmp_path: Path):
    runner = DockerSandboxRunner()
    cmd = CommandPolicy.resolve("maven_test")
    argv = runner.build_docker_argv(tmp_path, cmd)
    joined = " ".join(argv)
    assert "--network=none" in argv
    assert "--cap-drop=ALL" in argv
    assert "--security-opt=no-new-privileges" in argv
    assert "--privileged" not in joined
    assert "docker.sock" not in joined


def test_patch_service_enforces_scope_and_base_commit(tmp_path: Path):
    repo_dir = tmp_path / "repo"
    head = _init_git_repo(repo_dir)
    svc = PatchService()

    # Scope violation: touches README.md not in allowed_files
    bad_diff = """--- a/README.md
+++ b/README.md
@@ -1 +1 @@
-old
+new
"""
    with pytest.raises(PatchScopeError):
        svc.apply_patch(repo_dir, bad_diff, head, allowed_files=["src/app.py"], forbidden_files=[], max_changed_files=3)

    # Secret violation
    env_diff = """--- a/.env
+++ b/.env
@@ -1 +1 @@
-SECRET=topsecret
+SECRET=hacked
"""
    with pytest.raises(PatchScopeError):
        svc.apply_patch(repo_dir, env_diff, head, allowed_files=[".env"], forbidden_files=[], max_changed_files=3)

    # Stale base commit detection
    good_diff = """--- a/src/app.py
+++ b/src/app.py
@@ -1,2 +1,2 @@
 def add(a, b):
-    return a + b
+    return int(a) + int(b)
"""
    with pytest.raises(PatchApplyError):
        svc.apply_patch(
            repo_dir, good_diff, "0000000000000000000000000000000000000000", ["src/app.py"], [], 3
        )

    # Valid patch applies cleanly
    touched = svc.apply_patch(repo_dir, good_diff, head, ["src/app.py"], [], 3)
    assert touched == ["src/app.py"]
    assert "int(a)" in (repo_dir / "src/app.py").read_text(encoding="utf-8")


def test_redact_secrets(monkeypatch):
    from app.core.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaSyTestSecretKey12345")
    get_settings.cache_clear()
    out = redact_secrets("Failed calling with key AIzaSyTestSecretKey12345")
    assert "AIzaSyTestSecretKey12345" not in out
    assert "***REDACTED***" in out
    get_settings.cache_clear()
