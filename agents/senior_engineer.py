"""Senior Engineer (PR Reviewer) agent node."""
from __future__ import annotations

from langchain_core.messages import AIMessage

from config.prompts import SENIOR_ENGINEER_SYSTEM
from agents.base_agent import invoke_llm
from graphs.state import ProjectState
from tools.git_tools import git_diff
from utils.formatting import extract_json_block
from utils.logger import get_logger

log = get_logger(__name__)

STAGE = "senior_engineer"


def senior_engineer_node(state: ProjectState) -> dict:
    """Review the last code diff and gate progress."""
    log.info("[Senior Engineer] Reviewing code...")

    diff = git_diff(state["project_dir"])
    diff_excerpt = diff[:4000] if len(diff) > 4000 else diff

    user_content = (
        f"Code diff to review:\n```diff\n{diff_excerpt}\n```\n\n"
        f"Architecture context: {(state.get('architecture') or {}).get('adr_text', '')[:500]}\n\n"
        "Please produce a thorough code review in the JSON_REVIEW block."
    )

    response = invoke_llm(
        system_prompt=SENIOR_ENGINEER_SYSTEM,
        user_content=user_content,
    )

    review_data = extract_json_block(response, "JSON_REVIEW") or {}
    verdict: str = review_data.get("verdict", "CHANGES_REQUESTED")
    change_requests: list = review_data.get("change_requests", [])

    stage_status = dict(state.get("stage_status") or {})

    if verdict == "APPROVED":
        stage_status[STAGE] = "complete"
        next_agent = "security_agent"
        approved = True
        log.info("[Senior Engineer] PR APPROVED.")
    else:
        stage_status[STAGE] = "changes_requested"
        next_agent = "backend_developer"  # Send back to fix
        approved = False
        log.info("[Senior Engineer] PR CHANGES_REQUESTED. %d change requests.", len(change_requests))

    return {
        "messages": [AIMessage(content=response, name="senior_engineer")],
        "review_verdict": verdict,
        "review_comments": review_data.get("inline_comments", []),
        "review_approved": approved,
        "stage_status": stage_status,
        "current_stage": STAGE,
        "last_agent_output": (
            f"[PR Review] {verdict}. "
            + (f"{len(change_requests)} change requests." if change_requests else "")
        ),
        "progress_pct": 65.0,
        "next_agent": next_agent,
    }
