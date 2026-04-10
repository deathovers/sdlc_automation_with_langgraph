"""Reusable multi-agent debate subgraph.

Flow:
  START → proposer → critics (parallel) → synthesiser → consensus_judge
            ↑                                                  |
            └──────────── retry if not approved ───────────────┘
"""
from __future__ import annotations

import json
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from langgraph.graph import StateGraph, END, START

from config.prompts import (
    ARCHITECT_SYSTEM,
    SECURITY_AGENT_SYSTEM,
    PERFORMANCE_AGENT_SYSTEM,
    SCALABILITY_CRITIC_SYSTEM,
    DEBATE_JUDGE_SYSTEM,
)
from config.settings import settings
from agents.base_agent import invoke_llm
from graphs.state import DebateState
from utils.formatting import extract_json_block
from utils.logger import get_logger

log = get_logger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
#  DEBATE NODES
# ─────────────────────────────────────────────────────────────────────────────

def proposer_node(state: DebateState) -> dict:
    """Architect / proposer agent refines the proposal (after round 0 this is a revision)."""
    round_num = state.get("round", 0)
    log.info("[Debate] Proposer – round %d", round_num)

    critiques_text = "\n\n".join(state.get("critiques", []))

    if round_num == 0:
        # First round: use the initial proposal already in state
        proposal = state.get("proposal") or "No initial proposal provided."
    else:
        # Subsequent rounds: refine based on critiques
        user_content = (
            f"Topic: {state['topic']}\n\n"
            f"Your previous proposal:\n{state.get('proposal', '')}\n\n"
            f"Critiques from reviewers:\n{critiques_text}\n\n"
            "Revise your proposal to address all Critical and High severity concerns. "
            "Be specific about how each concern is addressed."
        )
        proposal = invoke_llm(
            system_prompt=ARCHITECT_SYSTEM,
            user_content=user_content,
            temperature=settings.debate_temperature,
        )

    return {
        "messages": [AIMessage(content=proposal, name="proposer")],
        "proposal": proposal,
        "critiques": [],  # Reset critiques for this round
    }


def security_critic_node(state: DebateState) -> dict:
    """Security Agent attacks the proposal."""
    log.info("[Debate] Security critic")
    user_content = (
        f"Proposal to review for security:\n\n{state.get('proposal', '')}\n\n"
        "List all security concerns with severity. Be thorough – find every OWASP risk."
    )
    critique = invoke_llm(
        system_prompt=SECURITY_AGENT_SYSTEM,
        user_content=user_content,
        temperature=settings.debate_temperature,
    )
    current_critiques = list(state.get("critiques") or [])
    current_critiques.append(f"[Security Agent]:\n{critique}")
    return {
        "messages": [AIMessage(content=critique, name="security_critic")],
        "critiques": current_critiques,
    }


def performance_critic_node(state: DebateState) -> dict:
    """Performance Agent attacks the proposal."""
    log.info("[Debate] Performance critic")
    user_content = (
        f"Proposal to review for performance:\n\n{state.get('proposal', '')}\n\n"
        "List all performance and scalability concerns. Challenge every bottleneck."
    )
    critique = invoke_llm(
        system_prompt=PERFORMANCE_AGENT_SYSTEM,
        user_content=user_content,
        temperature=settings.debate_temperature,
    )
    current_critiques = list(state.get("critiques") or [])
    current_critiques.append(f"[Performance Agent]:\n{critique}")
    return {
        "messages": [AIMessage(content=critique, name="performance_critic")],
        "critiques": current_critiques,
    }


def scalability_critic_node(state: DebateState) -> dict:
    """Scalability Critic attacks the proposal."""
    log.info("[Debate] Scalability critic")
    user_content = (
        f"Architecture proposal to stress-test:\n\n{state.get('proposal', '')}\n\n"
        "Challenge every scalability assumption. Will this survive 10x traffic?"
    )
    critique = invoke_llm(
        system_prompt=SCALABILITY_CRITIC_SYSTEM,
        user_content=user_content,
        temperature=settings.debate_temperature,
    )
    current_critiques = list(state.get("critiques") or [])
    current_critiques.append(f"[Scalability Critic]:\n{critique}")
    return {
        "messages": [AIMessage(content=critique, name="scalability_critic")],
        "critiques": current_critiques,
    }


def consensus_judge_node(state: DebateState) -> dict:
    """LLM judge evaluates whether consensus has been reached."""
    log.info("[Debate] Consensus judge – round %d", state.get("round", 0))

    critiques_text = "\n\n".join(state.get("critiques", []))
    proposal = state.get("proposal", "")

    user_content = (
        f"Proposal:\n{proposal[:3000]}\n\n"
        f"All critiques:\n{critiques_text[:3000]}\n\n"
        "Evaluate consensus. Output JSON only."
    )

    judge_response = invoke_llm(
        system_prompt=DEBATE_JUDGE_SYSTEM,
        user_content=user_content,
        temperature=0.1,
    )

    # Parse judge response
    try:
        # Strip any markdown fences if present
        clean = judge_response.strip().strip("```json").strip("```").strip()
        verdict = json.loads(clean)
    except Exception:
        verdict = extract_json_block(judge_response, None) or {}

    consensus_score = float(verdict.get("consensus_score", 0.0))
    approved = bool(verdict.get("approved", False))
    threshold = state.get("consensus_threshold", settings.consensus_threshold)
    current_round = state.get("round", 0)
    max_rounds = state.get("max_rounds", settings.max_debate_rounds)

    # Force approve after max rounds to prevent infinite loops
    if current_round >= max_rounds - 1:
        log.warning("[Debate] Reached max rounds (%d). Forcing approval.", max_rounds)
        approved = True

    log.info(
        "[Debate] Round %d consensus=%.2f approved=%s (threshold=%.2f)",
        current_round, consensus_score, approved, threshold,
    )

    return {
        "messages": [AIMessage(content=judge_response, name="consensus_judge")],
        "consensus_score": consensus_score,
        "approved": approved or consensus_score >= threshold,
        "round": current_round + 1,
    }


# ─────────────────────────────────────────────────────────────────────────────
#  ROUTING
# ─────────────────────────────────────────────────────────────────────────────

def should_continue_debate(state: DebateState) -> str:
    if state.get("approved"):
        return "approved"
    if state.get("round", 0) >= state.get("max_rounds", settings.max_debate_rounds):
        return "approved"  # Force finish
    return "retry"


# ─────────────────────────────────────────────────────────────────────────────
#  BUILD SUBGRAPH
# ─────────────────────────────────────────────────────────────────────────────

def build_debate_subgraph() -> "CompiledGraph":
    """Compile and return the reusable debate subgraph."""
    workflow = StateGraph(DebateState)

    workflow.add_node("proposer", proposer_node)
    workflow.add_node("security_critic", security_critic_node)
    workflow.add_node("performance_critic", performance_critic_node)
    workflow.add_node("scalability_critic", scalability_critic_node)
    workflow.add_node("consensus_judge", consensus_judge_node)

    workflow.add_edge(START, "proposer")
    workflow.add_edge("proposer", "security_critic")
    workflow.add_edge("security_critic", "performance_critic")
    workflow.add_edge("performance_critic", "scalability_critic")
    workflow.add_edge("scalability_critic", "consensus_judge")
    workflow.add_conditional_edges(
        "consensus_judge",
        should_continue_debate,
        {"approved": END, "retry": "proposer"},
    )

    return workflow.compile()


# Singleton instance
debate_graph = build_debate_subgraph()
