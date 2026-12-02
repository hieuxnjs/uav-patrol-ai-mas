from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class AgentEvalSample:
    task_succeeded: bool
    schema_valid_first_try: bool
    requirements_total: int
    requirements_covered: int
    handoff_fields_expected: int
    handoff_fields_present: int
    total_tokens: int
    latency_ms: int
    retries: int
    had_hallucination_or_scope_error: bool


@dataclass(frozen=True)
class PromptEvalReport:
    sample_count: int
    task_success_rate: float
    schema_validity_rate: float
    requirement_coverage: float
    handoff_accuracy: float
    avg_tokens: float
    avg_latency_ms: float
    retry_rate: float
    error_rate: float


def compute_eval_metrics(samples: Iterable[AgentEvalSample]) -> PromptEvalReport:
    items = list(samples)
    if not items:
        return PromptEvalReport(0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)

    n = len(items)
    req_total = sum(max(0, s.requirements_total) for s in items)
    req_cov = sum(min(s.requirements_covered, s.requirements_total) for s in items)
    hf_exp = sum(max(0, s.handoff_fields_expected) for s in items)
    hf_pres = sum(min(s.handoff_fields_present, s.handoff_fields_expected) for s in items)

    return PromptEvalReport(
        sample_count=n,
        task_success_rate=round(sum(1 for s in items if s.task_succeeded) / n, 4),
        schema_validity_rate=round(sum(1 for s in items if s.schema_valid_first_try) / n, 4),
        requirement_coverage=round((req_cov / req_total) if req_total else 1.0, 4),
        handoff_accuracy=round((hf_pres / hf_exp) if hf_exp else 1.0, 4),
        avg_tokens=round(sum(s.total_tokens for s in items) / n, 2),
        avg_latency_ms=round(sum(s.latency_ms for s in items) / n, 2),
        retry_rate=round(sum(1 for s in items if s.retries > 0) / n, 4),
        error_rate=round(sum(1 for s in items if s.had_hallucination_or_scope_error) / n, 4),
    )


def should_promote_prompt(baseline: PromptEvalReport, candidate: PromptEvalReport) -> tuple[bool, str]:
    """Offline promotion gate: reject token savings that degrade accuracy or schema validity."""
    if candidate.sample_count == 0:
        return False, "No evaluation samples."
    if candidate.schema_validity_rate < baseline.schema_validity_rate:
        return False, "Schema validity regressed."
    if candidate.handoff_accuracy < baseline.handoff_accuracy:
        return False, "Handoff accuracy regressed."
    if candidate.error_rate > baseline.error_rate:
        return False, "Error/hallucination rate increased."
    if candidate.task_success_rate < baseline.task_success_rate:
        return False, "Task success rate regressed."
    if (
        candidate.task_success_rate > baseline.task_success_rate
        or candidate.requirement_coverage > baseline.requirement_coverage
        or candidate.avg_tokens < baseline.avg_tokens
    ):
        return True, "Candidate passes quality gates and improves or saves tokens safely."
    return False, "No measurable improvement over baseline."
