"""Product Manager agent node."""
from __future__ import annotations

from langchain_core.messages import AIMessage

from config.prompts import PRODUCT_MANAGER_SYSTEM
from agents.base_agent import invoke_llm, build_context_summary
from graphs.state import ProjectState
from utils.formatting import extract_json_block
from utils.logger import get_logger

log = get_logger(__name__)

STAGE = "product_manager"


def product_manager_node(state: ProjectState) -> dict:
    """Generate the Product Requirements Document from the user's requirement."""
    log.info("[PM] Generating PRD...")

    user_content = (
        f"Project Requirement:\n{state['project_requirement']}\n\n"
        "Please produce the full PRD and JSON user stories now."
    )

    response = invoke_llm(
        system_prompt=PRODUCT_MANAGER_SYSTEM,
        user_content=user_content,
    )

    # Parse user stories from response
    user_stories = extract_json_block(response, "JSON_USER_STORIES")

    stage_status = dict(state.get("stage_status") or {})
    stage_status[STAGE] = "complete"

    log.info("[PM] PRD generated. User stories: %d", len(user_stories or []))

    return {
        "messages": [AIMessage(content=response, name="product_manager")],
        "prd": response,
        "user_stories": user_stories or [],
        "stage_status": stage_status,
        "current_stage": STAGE,
        "last_agent_output": f"[Product Manager] PRD created with {len(user_stories or [])} user stories.",
        "progress_pct": 10.0,
        "next_agent": "analyst",
    }
