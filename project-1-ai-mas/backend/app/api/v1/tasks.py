from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.repositories import TaskRepository
from app.schemas.patch import PatchOut
from app.schemas.task import ArtifactOut, AuditLogOut, TaskOut, TestRunOut
from app.services.task_service import TaskService

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("/{task_id}", response_model=TaskOut)
def get_task(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return TaskService(db).get_task(task_id)


@router.get("/{task_id}/artifacts", response_model=list[ArtifactOut])
def list_artifacts(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    TaskService(db).get_task(task_id)
    return TaskRepository(db).list_artifacts(task_id)


@router.get("/{task_id}/diff", response_model=list[PatchOut])
def get_task_diffs(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    TaskService(db).get_task(task_id)
    return TaskRepository(db).list_patches(task_id)


@router.get("/{task_id}/test-runs", response_model=list[TestRunOut])
def list_test_runs(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    TaskService(db).get_task(task_id)
    return TaskRepository(db).list_test_runs(task_id)


@router.get("/{task_id}/audit-logs", response_model=list[AuditLogOut])
def list_audit_logs(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    TaskService(db).get_task(task_id)
    return TaskRepository(db).list_audit_logs(task_id)
