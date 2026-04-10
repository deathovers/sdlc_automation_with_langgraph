"""SQLAlchemy models for project persistence."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, Session


class Base(DeclarativeBase):
    pass


class Project(Base):
    __tablename__ = "projects"

    id = Column(String(36), primary_key=True)
    name = Column(String(255), nullable=False)
    requirement = Column(Text, nullable=False)
    project_dir = Column(Text, nullable=False)
    status = Column(String(50), default="in_progress")  # in_progress | complete | failed
    progress_pct = Column(Float, default=0.0)

    # Serialised artifacts
    prd = Column(Text, nullable=True)
    trd = Column(Text, nullable=True)
    architecture_json = Column(Text, nullable=True)
    code_files_json = Column(Text, nullable=True)
    documentation_json = Column(Text, nullable=True)
    stage_status_json = Column(Text, nullable=True)

    # Quality gate results
    security_approved = Column(Integer, default=0)   # 0 = False, 1 = True
    performance_approved = Column(Integer, default=0)
    qa_approved = Column(Integer, default=0)
    review_approved = Column(Integer, default=0)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # ── JSON helpers ──────────────────────────────────────────────────────────

    def get_code_files(self) -> dict:
        if self.code_files_json:
            try:
                return json.loads(self.code_files_json)
            except Exception:
                pass
        return {}

    def set_code_files(self, files: dict) -> None:
        self.code_files_json = json.dumps(files, default=str)

    def get_documentation(self) -> dict:
        if self.documentation_json:
            try:
                return json.loads(self.documentation_json)
            except Exception:
                pass
        return {}

    def set_documentation(self, docs: dict) -> None:
        self.documentation_json = json.dumps(docs, default=str)

    def get_stage_status(self) -> dict:
        if self.stage_status_json:
            try:
                return json.loads(self.stage_status_json)
            except Exception:
                pass
        return {}

    def set_stage_status(self, status: dict) -> None:
        self.stage_status_json = json.dumps(status, default=str)

    def get_architecture(self) -> dict:
        if self.architecture_json:
            try:
                return json.loads(self.architecture_json)
            except Exception:
                pass
        return {}

    def set_architecture(self, arch: dict) -> None:
        self.architecture_json = json.dumps(arch, default=str)

    def __repr__(self) -> str:
        return f"<Project id={self.id} name={self.name!r} status={self.status}>"
