from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import AgentOutputBase

QAFailureCategory = Literal[
    "none",
    "compile_error",
    "test_failure",
    "dependency_error",
    "environment_error",
    "scope_violation",
    "requirement_gap",
    "race_condition",
    "n_plus_one_query",
    "media_pipeline_error",
    "api_contract_error",
]

QARecommendation = Literal["PROCEED_TO_REVIEW", "RETURN_TO_DEVELOPER", "ABORT_ENVIRONMENT"]


class BuildInfo(BaseModel):
    command: str
    exit_code: int


class TestCounts(BaseModel):
    total: int = 0
    passed: int = 0
    failed: int = 0
    skipped: int = 0


class TestFailureDetail(BaseModel):
    test: str
    category: str = "assertion_failure"
    message: str = ""
    relevant_stack_lines: list[str] = Field(default_factory=list)


class BugReportItem(BaseModel):
    """Structured defect item handed back from Tester Agent to Developer Agent."""

    bug_id: str = Field(default="BUG_001", max_length=32)
    severity: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"] = "HIGH"
    category: str = Field(default="test_failure", max_length=64)
    description: str = Field(min_length=1, max_length=600)
    reproduction_steps: list[str] = Field(default_factory=list, max_length=10)
    evidence: str = Field(default="", max_length=600)
    suggested_area: str = Field(default="", max_length=200)


class QAClassifierOutput(AgentOutputBase):
    """Output returned by QA LLM classifier on failed sandbox output."""

    category: QAFailureCategory = "test_failure"
    failure_summary: str = Field(min_length=1, max_length=1200)
    uncovered_criteria: list[str] = Field(default_factory=list)
    repair_hint: str = Field(default="", max_length=800)
    bugs: list[BugReportItem] = Field(default_factory=list, max_length=10)
    recommendation: QARecommendation = "RETURN_TO_DEVELOPER"


class QATestReport(AgentOutputBase):
    """Normalized QA Report backed by real sandbox execution (Appendix B & Section 5.5)."""

    status: Literal["passed", "failed"]
    category: QAFailureCategory = "none"
    build: BuildInfo
    tests: TestCounts
    passed_tests: int = 0
    failed_tests: int = 0
    failures: list[TestFailureDetail] = Field(default_factory=list)
    failure_summary: str = ""
    evidence: str = ""
    uncovered_criteria: list[str] = Field(default_factory=list)
    repair_hint: str = ""
    bugs: list[BugReportItem] = Field(default_factory=list, max_length=10)
    recommendation: QARecommendation = "PROCEED_TO_REVIEW"
