from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import Project, User
from app.repositories import ProjectRepository, TaskRepository
from app.schemas.project import ProjectCreate


class ProjectService:
    def __init__(self, db: Session):
        self.projects = ProjectRepository(db)
        self.tasks = TaskRepository(db)

    def create_project(self, user: User, payload: ProjectCreate) -> Project:
        project = self.projects.create(
            owner_id=user.id,
            name=payload.name,
            repo_url=payload.repo_url,
            default_branch=payload.default_branch,
            language=payload.language,
            framework=payload.framework,
            summary=payload.summary,
            glossary=payload.glossary,
            settings_json=payload.settings_json,
        )
        self.tasks.add_audit_log(user.email, "project.created", "project", project.id, {"name": project.name})
        return project

    def list_projects(self) -> list[Project]:
        return self.projects.list_all()

    def get_project(self, project_id: str) -> Project:
        project = self.projects.get(project_id)
        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
        return project
