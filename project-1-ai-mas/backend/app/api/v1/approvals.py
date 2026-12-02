from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.schemas.task import (
    ApprovalDecisionRequest,
    ApproveDesignRequest,
    ConfirmRequirementsRequest,
    TaskOut,
)
from app.services.task_service import TaskService

router = APIRouter(prefix="/tasks", tags=["approvals"])


@router.post("/{task_id}/confirm-requirements", response_model=TaskOut)
async def confirm_requirements(
    task_id: str,
    payload: ConfirmRequirementsRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await TaskService(db).confirm_requirements(task_id, current_user, payload)


@router.post("/{task_id}/approve-design", response_model=TaskOut)
async def approve_design(
    task_id: str,
    payload: ApproveDesignRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await TaskService(db).approve_design(task_id, current_user, payload)


@router.post("/{task_id}/approve", response_model=TaskOut)
async def approve_patch(
    task_id: str,
    payload: ApprovalDecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await TaskService(db).approve_patch(task_id, current_user, payload)


@router.post("/{task_id}/reject", response_model=TaskOut)
async def reject_task(
    task_id: str,
    payload: ApprovalDecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await TaskService(db).reject_task(task_id, current_user, payload)
