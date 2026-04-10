"""File read/write tools for agents to persist generated code and docs."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from langchain_core.tools import tool
from utils.logger import get_logger

log = get_logger(__name__)


def write_file(project_dir: str, relative_path: str, content: str) -> str:
    """Write content to a file inside the project directory."""
    full_path = Path(project_dir) / relative_path
    full_path.parent.mkdir(parents=True, exist_ok=True)
    full_path.write_text(content, encoding="utf-8")
    log.info("Wrote file: %s", full_path)
    return f"Written: {relative_path} ({len(content)} bytes)"


def read_file(project_dir: str, relative_path: str) -> str:
    """Read a file from the project directory."""
    full_path = Path(project_dir) / relative_path
    if not full_path.exists():
        return f"ERROR: File not found: {relative_path}"
    try:
        return full_path.read_text(encoding="utf-8")
    except Exception as exc:
        return f"ERROR reading {relative_path}: {exc}"


def list_files(project_dir: str) -> list[str]:
    """List all files in the project directory."""
    base = Path(project_dir)
    if not base.exists():
        return []
    return [str(p.relative_to(base)) for p in base.rglob("*") if p.is_file()]


def write_multiple_files(project_dir: str, files: dict[str, str]) -> str:
    """Write multiple files at once from a {path: content} dict."""
    results = []
    for rel_path, content in files.items():
        results.append(write_file(project_dir, rel_path, content))
    return "\n".join(results)


# ─── LangChain Tool wrappers ─────────────────────────────────────────────────

@tool
def file_writer_tool(project_dir: str, file_path: str, content: str) -> str:
    """Write a file to the project directory.

    Args:
        project_dir: Absolute path to the project directory.
        file_path: Path relative to project_dir (e.g., "src/main.py").
        content: File content to write.
    """
    return write_file(project_dir, file_path, content)


@tool
def file_reader_tool(project_dir: str, file_path: str) -> str:
    """Read a file from the project directory.

    Args:
        project_dir: Absolute path to the project directory.
        file_path: Path relative to project_dir.
    """
    return read_file(project_dir, file_path)
