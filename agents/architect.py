"""Architect agent node – produces ADR after debate."""
from __future__ import annotations

from langchain_core.messages import AIMessage

from config.prompts import ARCHITECT_SYSTEM
from agents.base_agent import invoke_llm
from graphs.state import ProjectState
from utils.formatting import extract_json_block
from utils.logger import get_logger

log = get_logger(__name__)

STAGE = "architect"


def architect_node(state: ProjectState) -> dict:
    """Propose the architecture (initial proposal before debate)."""
    log.info("[Architect] Proposing architecture...")

    trd_excerpt = (state.get("trd") or "No TRD available.")[:3000]

    user_content = (
        f"TRD:\n\n{trd_excerpt}\n\n"
        "Please propose three tech stack options with scoring, then recommend the best one. "
        "This proposal will be reviewed by the Security, Performance, and Scalability agents."
    )

    response = invoke_llm(
        system_prompt=ARCHITECT_SYSTEM,
        user_content=user_content,
    )

    stage_status = dict(state.get("stage_status") or {})
    stage_status[STAGE] = "in_progress"

    return {
        "messages": [AIMessage(content=response, name="architect")],
        "debate_topic": "Architecture design and tech stack selection",
        "debate_proposals": [{"agent": "architect", "content": response}],
        "stage_status": stage_status,
        "current_stage": STAGE,
        "last_agent_output": "[Architect] Initial architecture proposal ready for debate.",
        "progress_pct": 28.0,
        "next_agent": "debate",
    }


def architect_finalise_node(state: ProjectState) -> dict:
    """Produce the final ADR after debate has reached consensus."""
    log.info("[Architect] Finalising architecture after debate...")

    # Gather all debate messages
    debate_summary = _build_debate_summary(state)

    user_content = (
        f"Original TRD:\n{(state.get('trd') or '')[:2000]}\n\n"
        f"Debate history:\n{debate_summary}\n\n"
        "All debate agents have approved. "
        "Now produce the final Architecture Decision Record and JSON architecture spec."
    )

    response = invoke_llm(
        system_prompt=ARCHITECT_SYSTEM,
        user_content=user_content,
    )

    arch_json = extract_json_block(response, "JSON_ARCHITECTURE")

    # Build architecture object
    architecture = {
        "adr_text": response,
        "tech_stack": (arch_json or {}).get("tech_stack", {}),
        "components": (arch_json or {}).get("components", []),
        "mermaid_diagram": (arch_json or {}).get("mermaid_diagram", ""),
    }

    stage_status = dict(state.get("stage_status") or {})
    stage_status[STAGE] = "complete"

    log.info("[Architect] Architecture finalised.")

    return {
        "messages": [AIMessage(content=response, name="architect_final")],
        "architecture": architecture,
        "stage_status": stage_status,
        "current_stage": STAGE,
        "last_agent_output": "[Architect] Architecture Decision Record finalised.",
        "progress_pct": 40.0,
        "next_agent": "backend_developer",
    }


def _build_debate_summary(state: ProjectState) -> str:
    critiques = state.get("debate_critiques") or []
    parts = []
    for c in critiques:
        agent = c.get("agent", "unknown")
        content = c.get("content", "")[:500]
        parts.append(f"[{agent}]: {content}")
    return "\n\n".join(parts) or "No debate critiques recorded."
