from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import AgentOutputBase


class RequirementItem(BaseModel):
    id: str = Field(min_length=1, max_length=32)  # FR-001 or NFR-001
    description: str = Field(min_length=1, max_length=500)
    priority: Literal["P0", "P1", "P2"] = "P0"


class UserStory(BaseModel):
    id: str = Field(min_length=1, max_length=32)
    epic_id: str = Field(default="", max_length=32)
    requirement_ids: list[str] = Field(default_factory=list, max_length=8)
    actor: str = Field(min_length=1, max_length=120)
    action: str = Field(min_length=1, max_length=500)
    value: str = Field(min_length=1, max_length=500)


class UseCaseItem(BaseModel):
    id: str = Field(min_length=1, max_length=32)  # UC-001
    title: str = Field(min_length=1, max_length=200)
    actor: str = Field(default="", max_length=120)
    main_flow: list[str] = Field(default_factory=list, max_length=10)
    exception_flows: list[str] = Field(default_factory=list, max_length=8)


class AcceptanceCriterion(BaseModel):
    id: str = Field(min_length=1, max_length=32)
    given: str = Field(min_length=1, max_length=500)
    when: str = Field(min_length=1, max_length=500)
    then: str = Field(min_length=1, max_length=500)


class BacklogTaskItem(BaseModel):
    epic_id: str = Field(default="EPIC-001", max_length=32)
    story_id: str = Field(default="US-01", max_length=32)
    task_id: str = Field(min_length=1, max_length=32)  # TASK-001
    title: str = Field(min_length=1, max_length=240)
    priority: Literal["P0", "P1", "P2"] = "P0"
    depends_on: list[str] = Field(default_factory=list, max_length=8)


class BAOutput(AgentOutputBase):
    """Structured BA Agent SDD artifact (Agile Scrum + Requirements Engineering)."""

    status: Literal["READY_FOR_ARCHITECT", "NEEDS_CLARIFICATION"] = "READY_FOR_ARCHITECT"
    summary: str = Field(min_length=1, max_length=1000)
    functional_requirements: list[RequirementItem] = Field(default_factory=list, max_length=15)
    non_functional_requirements: list[RequirementItem] = Field(default_factory=list, max_length=10)
    user_stories: list[UserStory] = Field(min_length=1, max_length=10)
    use_cases: list[UseCaseItem] = Field(default_factory=list, max_length=6)
    acceptance_criteria: list[AcceptanceCriterion] = Field(min_length=1, max_length=15)
    backlog_items: list[BacklogTaskItem] = Field(default_factory=list, max_length=12)
    assumptions: list[str] = Field(default_factory=list, max_length=10)
    open_questions: list[str] = Field(default_factory=list, max_length=10)
    out_of_scope: list[str] = Field(default_factory=list, max_length=10)
