"""Frontend Developer agent node."""
from __future__ import annotations

import json
from langchain_core.messages import AIMessage

from config.prompts import FRONTEND_DEVELOPER_SYSTEM
from config.settings import settings
from agents.base_agent import invoke_llm
from graphs.state import ProjectState
from tools.file_tools import write_multiple_files
from tools.git_tools import git_commit
from utils.formatting import extract_json_block
from utils.logger import get_logger

log = get_logger(__name__)

STAGE = "frontend_developer"


def frontend_developer_node(state: ProjectState) -> dict:
    """Implement the frontend application."""
    log.info("[Frontend Dev] Starting frontend implementation...")

    arch = state.get("architecture") or {}
    tech_stack = arch.get("tech_stack", {})
    frontend_tech = tech_stack.get("frontend", "React + TypeScript")

    # If the architecture specifies no frontend (API-only), skip
    if tech_stack and tech_stack.get("frontend", "").lower() in ("none", "n/a", "api only"):
        stage_status = dict(state.get("stage_status") or {})
        stage_status[STAGE] = "complete"
        return {
            "messages": [AIMessage(content="No frontend required for this project.", name="frontend_developer")],
            "stage_status": stage_status,
            "current_stage": STAGE,
            "last_agent_output": "[Frontend Dev] Skipped – API-only project.",
            "progress_pct": 60.0,
            "next_agent": "senior_engineer",
        }

    trd_excerpt = (state.get("trd") or "")[:2000]
    arch_excerpt = arch.get("adr_text", "")[:2000]

    # Build API spec summary from backend code files
    api_endpoints_summary = _summarise_api_endpoints(state)

    prompt = FRONTEND_DEVELOPER_SYSTEM
    user_content = (
        f"Architecture:\n{arch_excerpt}\n\n"
        f"TRD:\n{trd_excerpt}\n\n"
        f"Frontend framework: {frontend_tech}\n\n"
        f"Backend API endpoints:\n{api_endpoints_summary}\n\n"
        "Implement the complete frontend. Include components, pages, API integration, and basic tests. "
        "Output the final code in the JSON_FRONTEND block."
    )

    response = invoke_llm(system_prompt=prompt, user_content=user_content)
    frontend_data = extract_json_block(response, "JSON_FRONTEND") or {}

    files: dict[str, str] = frontend_data.get("files", {})
    commit_msg: str = frontend_data.get("git_commit", "feat: implement frontend")

    if files:
        write_multiple_files(state["project_dir"], files)
        log.info("[Frontend Dev] Wrote %d files.", len(files))
        try:
            git_commit(state["project_dir"], commit_msg)
        except Exception as exc:
            log.warning("Git commit failed: %s", exc)

    stage_status = dict(state.get("stage_status") or {})
    stage_status[STAGE] = "complete"

    existing_files = dict(state.get("code_files") or {})
    existing_files.update(files)

    test_results = frontend_data.get("test_results", {})

    return {
        "messages": [AIMessage(content=response, name="frontend_developer")],
        "code_files": existing_files,
        "stage_status": stage_status,
        "current_stage": STAGE,
        "last_agent_output": (
            f"[Frontend Dev] {len(files)} files written. "
            f"Tests: {test_results.get('passed', 0)} passed."
        ),
        "progress_pct": 60.0,
        "next_agent": "senior_engineer",
    }


def _summarise_api_endpoints(state: ProjectState) -> str:
    tech_spec = state.get("tech_spec") or {}
    endpoints = tech_spec.get("api_endpoints", [])
    if endpoints:
        return json.dumps(endpoints[:20], indent=2)
    return "See TRD for API specification."
