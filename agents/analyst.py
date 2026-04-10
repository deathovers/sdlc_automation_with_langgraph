"""Analyst agent node – converts PRD to TRD."""
from __future__ import annotations

from langchain_core.messages import AIMessage

from config.prompts import ANALYST_SYSTEM
from agents.base_agent import invoke_llm
from graphs.state import ProjectState
from utils.formatting import extract_json_block
from utils.logger import get_logger

log = get_logger(__name__)

STAGE = "analyst"


def analyst_node(state: ProjectState) -> dict:
    """Convert the PRD into a Technical Requirements Document."""
    log.info("[Analyst] Generating TRD...")

    user_content = (
        f"PRD to convert:\n\n{state.get('prd', 'No PRD available.')}\n\n"
        "Please produce the full TRD and JSON spec now."
    )

    response = invoke_llm(
        system_prompt=ANALYST_SYSTEM,
        user_content=user_content,
    )

    tech_spec = extract_json_block(response, "JSON_SPEC")

    stage_status = dict(state.get("stage_status") or {})
    stage_status[STAGE] = "complete"

    endpoints = len((tech_spec or {}).get("api_endpoints", []))
    models = len((tech_spec or {}).get("data_models", []))
    log.info("[Analyst] TRD done. %d endpoints, %d models", endpoints, models)

    return {
        "messages": [AIMessage(content=response, name="analyst")],
        "trd": response,
        "tech_spec": tech_spec or {},
        "stage_status": stage_status,
        "current_stage": STAGE,
        "last_agent_output": f"[Analyst] TRD created. {endpoints} endpoints, {models} data models.",
        "progress_pct": 20.0,
        "next_agent": "architect",
    }
