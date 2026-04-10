"""Team Lead / Supervisor agent node – orchestrates the entire SDLC graph."""
from __future__ import annotations

import json
from langchain_core.messages import AIMessage

from config.prompts import TEAM_LEAD_SYSTEM
from agents.base_agent import invoke_llm
from graphs.state import ProjectState
from utils.formatting import extract_json_block
from utils.logger import get_logger

log = get_logger(__name__)

# Map stage names to progress percentages
STAGE_PROGRESS: dict[str, float] = {
    "product_manager": 5.0,
    "analyst": 15.0,
    "architect": 25.0,
    "debate": 32.0,
    "backend_developer": 50.0,
    "frontend_developer": 58.0,
    "senior_engineer": 65.0,
    "security_agent": 72.0,
    "performance_agent": 78.0,
    "qa_agent": 85.0,
    "devops_agent": 92.0,
    "document_agent": 98.0,
    "FINISH": 100.0,
}


def team_lead_node(state: ProjectState) -> dict:
    """Decide which agent to run next based on current state."""
    log.info("[TeamLead] Evaluating state. Current stage: %s", state.get("current_stage"))

    # Build a compact state summary for the supervisor LLM
    state_summary = _build_state_summary(state)

    user_content = (
        f"Current project state:\n{state_summary}\n\n"
        "Decide which agent should act next. "
        "Output a JSON routing decision."
    )

    response = invoke_llm(
        system_prompt=TEAM_LEAD_SYSTEM,
        user_content=user_content,
    )

    # Parse routing decision
    routing = extract_json_block(response, None)  # Try direct JSON parse
    if not routing:
        routing = _parse_routing_from_text(response)

    next_agent = routing.get("next_agent", "FINISH") if routing else "FINISH"
    reason = routing.get("reason", "") if routing else ""

    log.info("[TeamLead] Routing to: %s | Reason: %s", next_agent, reason)

    return {
        "messages": [AIMessage(content=response, name="team_lead")],
        "next_agent": next_agent,
        "last_agent_output": f"[Team Lead] Routing to {next_agent}. {reason}",
        "progress_pct": STAGE_PROGRESS.get(next_agent, state.get("progress_pct", 0.0)),
    }


def _build_state_summary(state: ProjectState) -> str:
    stage_status = state.get("stage_status") or {}
    items = [
        f"Project: {state.get('project_name', 'Unknown')}",
        f"Requirement (excerpt): {(state.get('project_requirement') or '')[:200]}",
        f"Current stage: {state.get('current_stage', 'unknown')}",
        f"Stage statuses: {json.dumps(stage_status, indent=2)}",
        f"PRD ready: {bool(state.get('prd'))}",
        f"TRD ready: {bool(state.get('trd'))}",
        f"Architecture ready: {bool(state.get('architecture'))}",
        f"Code files: {len(state.get('code_files') or {})}",
        f"Review approved: {state.get('review_approved', False)}",
        f"Security approved: {state.get('security_approved', False)}",
        f"Performance approved: {state.get('performance_approved', False)}",
        f"QA approved: {state.get('qa_approved', False)}",
        f"Debate approved: {state.get('debate_approved', False)}",
        f"Retry count: {state.get('retry_count', 0)}",
    ]
    if state.get("current_errors"):
        items.append(f"Current errors: {state['current_errors']}")
    return "\n".join(items)


def _parse_routing_from_text(text: str) -> dict:
    """Attempt to extract next_agent from free-form text when JSON not found."""
    import re
    valid_agents = [
        "product_manager", "analyst", "architect", "debate",
        "backend_developer", "frontend_developer", "senior_engineer",
        "security_agent", "performance_agent", "qa_agent",
        "devops_agent", "document_agent", "FINISH",
    ]
    for agent in valid_agents:
        if agent.lower() in text.lower():
            return {"next_agent": agent, "reason": "Extracted from text."}
    return {"next_agent": "FINISH", "reason": "Could not determine routing."}
