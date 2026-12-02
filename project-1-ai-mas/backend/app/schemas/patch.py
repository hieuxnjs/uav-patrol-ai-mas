from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import AgentOutputBase


class DeveloperPatchOutput(AgentOutputBase):
    """Structured Developer Agent patch output (Section 5.4)."""

    patch: str = Field(min_length=1)
    changed_files: list[str] = Field(min_length=1, max_length=12)
    summary: str = Field(min_length=1, max_length=1000)
    assumptions: list[str] = Field(default_factory=list, max_length=10)
    commands_to_test: list[str] = Field(default_factory=list, max_length=5)


class PatchOut(BaseModel):
    id: str
    task_id: str
    base_commit: str
    branch_name: str
    diff: str
    changed_files_json: list[str]
    status: str
    attempt: int
    created_at: datetime

    model_config = {"from_attributes": True}
