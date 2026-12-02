from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.models import LLMUsage, User
from app.repositories import TaskRepository
from app.schemas.task import TaskUsageSummaryOut
from app.services.task_service import TaskService

router = APIRouter(tags=["usage"])


@router.get("/tasks/{task_id}/usage", response_model=TaskUsageSummaryOut)
def get_task_usage(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return TaskService(db).get_usage_summary(task_id)


@router.get("/usage/summary")
def get_global_usage_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    settings = get_settings()
    daily_tokens = TaskRepository(db).daily_usage_tokens()
    rows = db.execute(
        select(
            LLMUsage.agent_name,
            func.count(LLMUsage.id),
            func.coalesce(func.sum(LLMUsage.total_tokens), 0),
        ).group_by(LLMUsage.agent_name)
    ).all()
    by_agent = [
        {"agent_name": row[0], "calls": int(row[1]), "total_tokens": int(row[2])}
        for row in rows
    ]
    return {
        "daily_tokens": daily_tokens,
        "daily_team_budget": settings.daily_team_token_budget,
        "by_agent": by_agent,
    }
