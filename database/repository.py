"""Project repository – CRUD operations on the Project model."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Optional

from database.db import get_session
from database.models import Project
from graphs.state import ProjectState
from utils.logger import get_logger

log = get_logger(__name__)


def save_project_state(state: ProjectState) -> None:
    """Persist the current project state to the database."""
    with get_session() as session:
        project = session.get(Project, state["project_id"])
        if not project:
            project = Project(
                id=state["project_id"],
                name=state.get("project_name", "Unnamed"),
                requirement=state.get("project_requirement", ""),
                project_dir=state.get("project_dir", ""),
            )
            session.add(project)

        project.name = state.get("project_name", project.name)
        project.status = (
            "complete" if state.get("progress_pct", 0) >= 100 else "in_progress"
        )
        project.progress_pct = state.get("progress_pct", project.progress_pct)
        project.prd = state.get("prd")
        project.trd = state.get("trd")
        project.security_approved = int(state.get("security_approved", False))
        project.performance_approved = int(state.get("performance_approved", False))
        project.qa_approved = int(state.get("qa_approved", False))
        project.review_approved = int(state.get("review_approved", False))
        project.updated_at = datetime.now(timezone.utc)

        if state.get("architecture"):
            project.set_architecture(state["architecture"])
        if state.get("code_files"):
            project.set_code_files(state["code_files"])
        if state.get("documentation"):
            project.set_documentation(state["documentation"])
        if state.get("stage_status"):
            project.set_stage_status(state["stage_status"])


def load_project(project_id: str) -> Optional[Project]:
    """Load a project by ID."""
    with get_session() as session:
        return session.get(Project, project_id)


def list_projects() -> list[Project]:
    """Return all projects ordered by creation date descending."""
    with get_session() as session:
        return (
            session.query(Project)
            .order_by(Project.created_at.desc())
            .all()
        )


def delete_project(project_id: str) -> bool:
    """Delete a project and return True if it existed."""
    with get_session() as session:
        project = session.get(Project, project_id)
        if project:
            session.delete(project)
            return True
        return False
