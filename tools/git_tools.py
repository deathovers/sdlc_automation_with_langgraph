"""Git tool – simulates git operations via GitPython."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from langchain_core.tools import tool
from utils.logger import get_logger

log = get_logger(__name__)


def _get_repo(project_dir: str):
    """Get or initialise a git repository at project_dir."""
    try:
        import git  # type: ignore
    except ImportError:
        raise RuntimeError("GitPython is not installed. Run: pip install gitpython")

    path = Path(project_dir)
    path.mkdir(parents=True, exist_ok=True)

    if (path / ".git").exists():
        return git.Repo(str(path))

    repo = git.Repo.init(str(path))
    # Create an initial commit so HEAD exists
    gitignore = path / ".gitignore"
    gitignore.write_text("__pycache__/\n.env\n*.pyc\n")
    repo.index.add([".gitignore"])
    repo.index.commit("chore: initialise repository")
    return repo


def git_commit(project_dir: str, message: str, files: Optional[list[str]] = None) -> str:
    """Stage and commit files to the repository.

    Args:
        project_dir: Root of the git repository.
        message: Commit message (conventional commit format).
        files: List of relative file paths to stage. Pass None to stage all changes.

    Returns:
        Commit SHA and summary.
    """
    try:
        repo = _get_repo(project_dir)
        if files:
            repo.index.add(files)
        else:
            repo.git.add(A=True)
        commit = repo.index.commit(message)
        log.info("Committed %s: %s", commit.hexsha[:7], message)
        return f"Committed {commit.hexsha[:7]}: {message}"
    except Exception as exc:
        log.error("git_commit failed: %s", exc)
        return f"ERROR: {exc}"


def git_diff(project_dir: str, base: str = "HEAD~1") -> str:
    """Return a unified diff between the current state and base.

    Args:
        project_dir: Root of the git repository.
        base: The base ref (default: HEAD~1 to show last commit).
    """
    try:
        repo = _get_repo(project_dir)
        try:
            diff = repo.git.diff(base, "HEAD")
        except Exception:
            # Fallback if only one commit exists
            diff = repo.git.show("HEAD")
        return diff or "No changes."
    except Exception as exc:
        log.error("git_diff failed: %s", exc)
        return f"ERROR: {exc}"


def git_create_branch(project_dir: str, branch_name: str) -> str:
    """Create and checkout a new git branch."""
    try:
        repo = _get_repo(project_dir)
        new_branch = repo.create_head(branch_name)
        new_branch.checkout()
        return f"Switched to new branch '{branch_name}'"
    except Exception as exc:
        log.error("git_create_branch failed: %s", exc)
        return f"ERROR: {exc}"


def git_log(project_dir: str, max_count: int = 10) -> str:
    """Return the recent commit log."""
    try:
        repo = _get_repo(project_dir)
        entries = []
        for commit in repo.iter_commits(max_count=max_count):
            entries.append(f"{commit.hexsha[:7]} {commit.summary}")
        return "\n".join(entries) if entries else "No commits yet."
    except Exception as exc:
        return f"ERROR: {exc}"


# ─── LangChain Tool wrappers ─────────────────────────────────────────────────

@tool
def git_tool(action: str, project_dir: str, message: str = "", branch: str = "") -> str:
    """Perform git operations (commit, diff, branch, log).

    Args:
        action: One of commit | diff | branch | log.
        project_dir: Absolute path to the project directory.
        message: Commit message (required for commit action).
        branch: Branch name (required for branch action).
    """
    if action == "commit":
        return git_commit(project_dir, message)
    elif action == "diff":
        return git_diff(project_dir)
    elif action == "branch":
        return git_create_branch(project_dir, branch)
    elif action == "log":
        return git_log(project_dir)
    return f"Unknown action: {action}"
