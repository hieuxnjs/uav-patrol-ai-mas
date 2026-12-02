from __future__ import annotations

from dataclasses import dataclass

from app.core.config import get_settings
from app.llm.types import BudgetExhaustedError


@dataclass
class AgentTokenBudget:
    input_target: int
    output_max: int


AGENT_TOKEN_BUDGETS: dict[str, AgentTokenBudget] = {
    "BA": AgentTokenBudget(input_target=3000, output_max=900),
    "Architect": AgentTokenBudget(input_target=4000, output_max=1200),
    "Developer": AgentTokenBudget(input_target=6000, output_max=1500),
    "Repair": AgentTokenBudget(input_target=3500, output_max=1000),
    "QA": AgentTokenBudget(input_target=2500, output_max=700),
    "SchemaRepair": AgentTokenBudget(input_target=1000, output_max=400),
}


def estimate_tokens(text: str) -> int:
    """Fast character-based token heuristic (~4 chars/token) for pre-call budget checks."""
    return max(1, len(text) // 4)


class TokenBudgetManager:
    """Enforces per-task and daily team free-tier budgets (Section 8.7)."""

    def __init__(self, max_calls_per_task: int | None = None, max_tokens_per_task: int | None = None):
        settings = get_settings()
        self.max_calls_per_task = max_calls_per_task or settings.task_max_llm_calls
        self.max_tokens_per_task = max_tokens_per_task or settings.task_max_total_tokens
        self.daily_team_budget = settings.daily_team_token_budget

    def check_before_call(
        self,
        task_calls_so_far: int,
        task_tokens_so_far: int,
        daily_tokens_so_far: int,
    ) -> None:
        if task_calls_so_far >= self.max_calls_per_task:
            raise BudgetExhaustedError(
                f"Task LLM call limit reached ({task_calls_so_far}/{self.max_calls_per_task})."
            )
        if task_tokens_so_far >= self.max_tokens_per_task:
            raise BudgetExhaustedError(
                f"Task token budget exhausted ({task_tokens_so_far}/{self.max_tokens_per_task})."
            )
        if daily_tokens_so_far >= self.daily_team_budget:
            raise BudgetExhaustedError(
                f"Daily team token budget exhausted ({daily_tokens_so_far}/{self.daily_team_budget})."
            )
