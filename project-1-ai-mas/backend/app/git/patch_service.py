from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from app.sandbox.workspace import is_forbidden_path


class PatchScopeError(ValueError):
    """Raised when a patch violates allowed_files, forbidden_files, max_changed_files, or security rules."""


class PatchApplyError(RuntimeError):
    """Raised when git apply fails or base_commit is stale."""


@dataclass
class PatchValidationResult:
    touched_files: list[str]
    patch_text: str


_DIFF_HEADER_RE = re.compile(r"^(?:---|\+\+\+)\s+(?:[ab]/)?(.+?)\s*$", re.MULTILINE)


def extract_touched_files(diff_text: str) -> list[str]:
    files: list[str] = []
    seen: set[str] = set()
    for match in _DIFF_HEADER_RE.finditer(diff_text):
        path = match.group(1).strip()
        if path == "/dev/null":
            continue
        if path not in seen:
            seen.add(path)
            files.append(path)
    return files


class PatchService:
    """Validates file scope and applies unified diffs cleanly against a verified base_commit."""

    def validate_scope(
        self,
        diff_text: str,
        allowed_files: list[str],
        forbidden_files: list[str],
        max_changed_files: int,
    ) -> list[str]:
        touched = extract_touched_files(diff_text)
        if not touched:
            raise PatchScopeError("Patch does not modify any valid file.")

        if len(touched) > max_changed_files:
            raise PatchScopeError(
                f"Patch touches {len(touched)} files, exceeding max_changed_files={max_changed_files}."
            )

        allowed_set = {re.sub(r"^(\./)+", "", f.strip()) for f in allowed_files}
        forbidden_set = {re.sub(r"^(\./)+", "", f.strip()) for f in forbidden_files}

        for path in touched:
            norm = re.sub(r"^(\./)+", "", path.strip())
            if norm.startswith("/") or ".." in Path(norm).parts:
                raise PatchScopeError(f"Unsafe file path in patch: {path}")
            if is_forbidden_path(norm) or norm in forbidden_set:
                raise PatchScopeError(f"Patch modifies forbidden/sensitive file: {path}")
            if allowed_set and norm not in allowed_set:
                raise PatchScopeError(
                    f"Scope violation: '{path}' is outside architect allowed_files={sorted(allowed_set)}."
                )
        return touched

    def apply_patch(
        self,
        workspace_path: Path,
        diff_text: str,
        expected_base_commit: str,
        allowed_files: list[str],
        forbidden_files: list[str],
        max_changed_files: int,
    ) -> list[str]:
        touched = self.validate_scope(diff_text, allowed_files, forbidden_files, max_changed_files)

        head_proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(workspace_path),
            capture_output=True,
            text=True,
            check=False,
        )
        current_head = head_proc.stdout.strip()
        if expected_base_commit and current_head != expected_base_commit:
            raise PatchApplyError(
                f"Stale base commit detected (expected {expected_base_commit}, current {current_head})."
            )

        # Reset uncommitted work before applying a clean patch attempt
        subprocess.run(["git", "checkout", "--", "."], cwd=str(workspace_path), capture_output=True, check=False)
        subprocess.run(["git", "clean", "-fd"], cwd=str(workspace_path), capture_output=True, check=False)

        normalized_diff = diff_text if diff_text.endswith("\n") else diff_text + "\n"
        check_proc = subprocess.run(
            ["git", "apply", "--check", "--whitespace=nowarn", "-"],
            cwd=str(workspace_path),
            input=normalized_diff,
            capture_output=True,
            text=True,
            check=False,
        )
        if check_proc.returncode != 0:
            raise PatchApplyError(f"git apply --check failed: {check_proc.stderr.strip()}")

        apply_proc = subprocess.run(
            ["git", "apply", "--whitespace=nowarn", "-"],
            cwd=str(workspace_path),
            input=normalized_diff,
            capture_output=True,
            text=True,
            check=False,
        )
        if apply_proc.returncode != 0:
            raise PatchApplyError(f"git apply failed: {apply_proc.stderr.strip()}")

        return touched
