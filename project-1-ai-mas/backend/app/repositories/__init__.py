from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    AgentRun,
    Approval,
    Artifact,
    AuditLog,
    LLMUsage,
    Patch,
    Project,
    Task,
    TestRun,
    User,
)


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_email(self, email: str) -> Optional[User]:
        return self.db.scalar(select(User).where(User.email == email))

    def get_by_id(self, user_id: str) -> Optional[User]:
        return self.db.get(User, user_id)

    def create(self, email: str, password_hash: str, full_name: str, role: str) -> User:
        user = User(email=email, password_hash=password_hash, full_name=full_name, role=role)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user


class ProjectRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, **kwargs: Any) -> Project:
        project = Project(**kwargs)
        self.db.add(project)
        self.db.commit()
        self.db.refresh(project)
        return project

    def list_all(self) -> list[Project]:
        return list(self.db.scalars(select(Project).order_by(Project.created_at.desc())))

    def get(self, project_id: str) -> Optional[Project]:
        return self.db.get(Project, project_id)


class TaskRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, **kwargs: Any) -> Task:
        task = Task(**kwargs)
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def get(self, task_id: str) -> Optional[Task]:
        return self.db.get(Task, task_id)

    def list_by_project(self, project_id: str) -> list[Task]:
        return list(
            self.db.scalars(
                select(Task).where(Task.project_id == project_id).order_by(Task.created_at.desc())
            )
        )

    def update(self, task: Task, **fields: Any) -> Task:
        for k, v in fields.items():
            setattr(task, k, v)
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def add_agent_run(self, **kwargs: Any) -> AgentRun:
        run = AgentRun(**kwargs)
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        return run

    def update_agent_run(self, run: AgentRun, **fields: Any) -> AgentRun:
        for k, v in fields.items():
            setattr(run, k, v)
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        return run

    def add_artifact(
        self, task_id: str, artifact_type: str, content_json: dict[str, Any], created_by_agent: str
    ) -> Artifact:
        existing_max = self.db.scalar(
            select(func.max(Artifact.version)).where(
                Artifact.task_id == task_id, Artifact.type == artifact_type
            )
        )
        version = (existing_max or 0) + 1
        artifact = Artifact(
            task_id=task_id,
            type=artifact_type,
            version=version,
            content_json=content_json,
            created_by_agent=created_by_agent,
        )
        self.db.add(artifact)
        self.db.commit()
        self.db.refresh(artifact)
        return artifact

    def list_artifacts(self, task_id: str) -> list[Artifact]:
        return list(
            self.db.scalars(
                select(Artifact)
                .where(Artifact.task_id == task_id)
                .order_by(Artifact.created_at.asc(), Artifact.version.asc())
            )
        )

    def latest_artifact(self, task_id: str, artifact_type: str) -> Optional[Artifact]:
        return self.db.scalar(
            select(Artifact)
            .where(Artifact.task_id == task_id, Artifact.type == artifact_type)
            .order_by(Artifact.version.desc())
            .limit(1)
        )

    def add_patch(self, **kwargs: Any) -> Patch:
        patch = Patch(**kwargs)
        self.db.add(patch)
        self.db.commit()
        self.db.refresh(patch)
        return patch

    def latest_patch(self, task_id: str) -> Optional[Patch]:
        return self.db.scalar(
            select(Patch).where(Patch.task_id == task_id).order_by(Patch.created_at.desc()).limit(1)
        )

    def list_patches(self, task_id: str) -> list[Patch]:
        return list(
            self.db.scalars(select(Patch).where(Patch.task_id == task_id).order_by(Patch.created_at.desc()))
        )

    def add_test_run(self, **kwargs: Any) -> TestRun:
        tr = TestRun(**kwargs)
        self.db.add(tr)
        self.db.commit()
        self.db.refresh(tr)
        return tr

    def list_test_runs(self, task_id: str) -> list[TestRun]:
        return list(
            self.db.scalars(
                select(TestRun).where(TestRun.task_id == task_id).order_by(TestRun.created_at.desc())
            )
        )

    def add_approval(self, **kwargs: Any) -> Approval:
        approval = Approval(**kwargs)
        self.db.add(approval)
        self.db.commit()
        self.db.refresh(approval)
        return approval

    def add_llm_usage(self, **kwargs: Any) -> LLMUsage:
        usage = LLMUsage(**kwargs)
        self.db.add(usage)
        self.db.commit()
        self.db.refresh(usage)
        return usage

    def list_llm_usage(self, task_id: str) -> list[LLMUsage]:
        return list(
            self.db.scalars(
                select(LLMUsage).where(LLMUsage.task_id == task_id).order_by(LLMUsage.created_at.asc())
            )
        )

    def task_usage_totals(self, task_id: str) -> tuple[int, int]:
        row = self.db.execute(
            select(func.count(LLMUsage.id), func.coalesce(func.sum(LLMUsage.total_tokens), 0)).where(
                LLMUsage.task_id == task_id
            )
        ).one()
        return int(row[0] or 0), int(row[1] or 0)

    def daily_usage_tokens(self) -> int:
        start_of_day = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        total = self.db.scalar(
            select(func.coalesce(func.sum(LLMUsage.total_tokens), 0)).where(
                LLMUsage.created_at >= start_of_day
            )
        )
        return int(total or 0)

    def add_audit_log(
        self,
        actor: str,
        action: str,
        resource_type: str,
        resource_id: str,
        metadata_json: Optional[dict[str, Any]] = None,
        task_id: Optional[str] = None,
    ) -> AuditLog:
        log = AuditLog(
            task_id=task_id,
            actor=actor,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata_json=metadata_json or {},
        )
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log

    def list_audit_logs(self, task_id: str) -> list[AuditLog]:
        return list(
            self.db.scalars(
                select(AuditLog).where(AuditLog.task_id == task_id).order_by(AuditLog.created_at.asc())
            )
        )
