from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class SandboxResult:
    command: str
    exit_code: int
    stdout: str
    stderr: str
    duration_ms: int
    test_summary: dict[str, Any] = field(default_factory=dict)
    environment_error: bool = False


class SandboxRunner(ABC):
    @abstractmethod
    def run_command(self, workspace_path: Path, command_id: str) -> SandboxResult:
        """Execute an allowlisted command inside an isolated workspace."""
