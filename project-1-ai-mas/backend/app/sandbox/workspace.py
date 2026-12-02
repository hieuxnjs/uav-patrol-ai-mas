from __future__ import annotations

import re
from pathlib import Path

FORBIDDEN_PATH_PATTERNS = (
    re.compile(r"(^|/)\.env(\.|$)", re.IGNORECASE),
    re.compile(r"(^|/)\.git(/|$)", re.IGNORECASE),
    re.compile(r"\.(pem|key|p12|pfx|jks)$", re.IGNORECASE),
    re.compile(r"(^|/)(id_rsa|id_ed25519|secrets?|credentials?)($|/|\.)", re.IGNORECASE),
    re.compile(r"(^|/)\.github/workflows/", re.IGNORECASE),
)


class WorkspaceSecurityError(ValueError):
    """Raised when a path or file operation violates workspace isolation rules."""


def is_forbidden_path(rel_path: str) -> bool:
    normalized = rel_path.replace("\\", "/").lstrip("/")
    return any(pattern.search(normalized) for pattern in FORBIDDEN_PATH_PATTERNS)


def resolve_safe_path(workspace_root: Path, relative_path: str, allow_missing: bool = False) -> Path:
    """Resolve a path strictly inside workspace_root, rejecting traversal, symlinks, and secrets."""
    if not relative_path or relative_path.startswith("/") or relative_path.startswith("\\"):
        raise WorkspaceSecurityError(f"Absolute paths are forbidden: {relative_path}")

    parts = Path(relative_path).parts
    if ".." in parts:
        raise WorkspaceSecurityError(f"Path traversal is forbidden: {relative_path}")

    if is_forbidden_path(relative_path):
        raise WorkspaceSecurityError(f"Access to sensitive/forbidden path denied: {relative_path}")

    root_resolved = workspace_root.resolve()
    target = (root_resolved / relative_path).resolve()

    if target != root_resolved and root_resolved not in target.parents:
        raise WorkspaceSecurityError(f"Path escapes workspace root: {relative_path}")

    if not allow_missing and not target.exists():
        raise FileNotFoundError(f"File not found in workspace: {relative_path}")

    return target


class SafeWorkspaceTools:
    """Allowlisted read-only inspection tools exposed to Developer Agent (Section 12.4)."""

    def __init__(self, workspace_root: Path):
        self.root = workspace_root.resolve()

    def list_files(self, max_files: int = 150) -> list[str]:
        files: list[str] = []
        for p in sorted(self.root.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(self.root).as_posix()
            if rel.startswith(".git/") or rel.startswith("target/") or rel.startswith("node_modules/"):
                continue
            if is_forbidden_path(rel):
                continue
            files.append(rel)
            if len(files) >= max_files:
                break
        return files

    def read_file(self, relative_path: str, start_line: int = 1, end_line: int = 200) -> str:
        target = resolve_safe_path(self.root, relative_path)
        lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
        s = max(0, start_line - 1)
        e = min(len(lines), end_line)
        numbered = [f"{idx + 1}: {line}" for idx, line in enumerate(lines[s:e], start=s)]
        return "\n".join(numbered)

    def search_text(self, query: str, max_hits: int = 30) -> list[str]:
        if not query.strip():
            return []
        hits: list[str] = []
        for rel in self.list_files(max_files=300):
            try:
                content = (self.root / rel).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for line_no, line in enumerate(content.splitlines(), start=1):
                if query in line:
                    hits.append(f"{rel}:{line_no}: {line.strip()[:160]}")
                    if len(hits) >= max_hits:
                        return hits
        return hits
