"""Backend Developer agent node – writes, tests, and commits backend code."""
from __future__ import annotations

import json
from pathlib import Path

from langchain_core.messages import AIMessage

from config.prompts import BACKEND_DEVELOPER_SYSTEM
from config.settings import settings
from agents.base_agent import invoke_llm
from graphs.state import ProjectState
from tools.file_tools import write_multiple_files
from tools.git_tools import git_commit
from tools.test_runner import run_pytest
from utils.formatting import extract_json_block
from utils.logger import get_logger

log = get_logger(__name__)

STAGE = "backend_developer"


def backend_developer_node(state: ProjectState) -> dict:
    """Implement the backend: write code, run tests, iterate until passing."""
    log.info("[Backend Dev] Starting backend implementation...")

    arch = state.get("architecture") or {}
    tech_stack = arch.get("tech_stack", {})
    trd_excerpt = (state.get("trd") or "")[:2500]
    arch_excerpt = arch.get("adr_text", "")[:2500]
    project_dir = state["project_dir"]

    prompt = BACKEND_DEVELOPER_SYSTEM.format(max_attempts=settings.max_code_fix_attempts)
    user_content = (
        f"Architecture:\n{arch_excerpt}\n\n"
        f"TRD:\n{trd_excerpt}\n\n"
        f"Tech stack: {json.dumps(tech_stack, indent=2)}\n\n"
        f"Project directory: {project_dir}\n\n"
        "Implement the complete backend. Include all routes, models, services, and tests. "
        "Output the final code in the JSON_BACKEND block."
    )

    response = invoke_llm(system_prompt=prompt, user_content=user_content)
    backend_data = extract_json_block(response, "JSON_BACKEND") or {}

    files: dict[str, str] = backend_data.get("files", {})
    commit_msg: str = backend_data.get("git_commit", "feat: implement backend")
    reported_results: dict = backend_data.get("test_results", {})

    # Write files to disk
    if files:
        write_multiple_files(project_dir, files)
        log.info("[Backend Dev] Wrote %d files.", len(files))

    # Run actual tests and retry on failure
    actual_results = _run_tests_with_retry(
        state, files, project_dir, prompt, user_content, response
    )

    # Commit to git
    if files:
        try:
            git_commit(project_dir, commit_msg)
        except Exception as exc:
            log.warning("Git commit failed: %s", exc)

    stage_status = dict(state.get("stage_status") or {})
    stage_status[STAGE] = "complete"

    existing_files = dict(state.get("code_files") or {})
    existing_files.update(files)

    passed = actual_results.get("passed", reported_results.get("passed", 0))
    failed = actual_results.get("failed", reported_results.get("failed", 0))
    coverage = actual_results.get("coverage", reported_results.get("coverage", "N/A"))

    log.info("[Backend Dev] Done. passed=%s failed=%s coverage=%s", passed, failed, coverage)

    return {
        "messages": [AIMessage(content=response, name="backend_developer")],
        "code_files": existing_files,
        "test_files": {k: v for k, v in files.items() if "test" in k.lower()},
        "stage_status": stage_status,
        "current_stage": STAGE,
        "last_agent_output": (
            f"[Backend Dev] {len(files)} files written. "
            f"Tests: {passed} passed, {failed} failed, coverage {coverage}."
        ),
        "progress_pct": 55.0,
        "next_agent": "frontend_developer",
    }


def _run_tests_with_retry(
    state: ProjectState,
    files: dict,
    project_dir: str,
    system_prompt: str,
    original_user_content: str,
    original_response: str,
) -> dict:
    """Run tests, and if they fail, ask the LLM to fix and retry."""
    max_attempts = settings.max_code_fix_attempts
    result = run_pytest(project_dir)

    for attempt in range(max_attempts):
        if result.success:
            break
        log.warning("[Backend Dev] Test failures (attempt %d/%d). Asking LLM to fix...", attempt + 1, max_attempts)

        fix_prompt = (
            f"The following tests failed:\n{result.output[-2000:]}\n\n"
            "Analyse the failures, fix the code, and output the corrected files "
            "in the ---JSON_BACKEND--- block."
        )
        fix_response = invoke_llm(system_prompt=system_prompt, user_content=fix_prompt)
        fix_data = extract_json_block(fix_response, "JSON_BACKEND") or {}
        fixed_files = fix_data.get("files", {})
        if fixed_files:
            write_multiple_files(project_dir, fixed_files)
            files.update(fixed_files)
            result = run_pytest(project_dir)

    return result.to_dict()
