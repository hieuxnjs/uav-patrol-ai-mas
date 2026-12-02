from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    repo_url: str = Field(min_length=1, max_length=500)
    default_branch: str = Field(default="main", min_length=1, max_length=120)
    language: str = Field(default="java", max_length=64)
    framework: str = Field(default="spring-boot", max_length=64)
    summary: str = Field(default="", max_length=4000)
    glossary: str = Field(default="", max_length=4000)
    settings_json: dict[str, Any] = Field(default_factory=dict)


class ProjectOut(BaseModel):
    id: str
    owner_id: str
    name: str
    repo_url: str
    default_branch: str
    language: str
    framework: str
    summary: str
    glossary: str
    settings_json: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}
