from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class AgentOutputBase(BaseModel):
    """Common traceability fields required on every Agent output (Section 5.1)."""

    artifact_version: int = 1
    task_id: str = ""
    agent_name: str = ""
    model_id: str = ""
    missing_information: list[str] = Field(default_factory=list)


class MessageResponse(BaseModel):
    message: str
    detail: Optional[dict[str, Any]] = None


class TimestampSchema(BaseModel):
    created_at: datetime
