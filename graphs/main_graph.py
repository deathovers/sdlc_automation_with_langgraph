"""Main LangGraph for the AgenticDevAgency SDLC workflow.

Graph topology (simplified):
  START
    │
    ▼
  [supervisor]  ◄─────────────────────────────────────────┐
    │ (routes based on next_agent)                         │
    ├──► product_manager ──────────────────────────────────┤
    ├──► analyst ──────────────────────────────────────────┤
    ├──► architect ──► debate_wrapper ──► architect_final ─┤
    ├──► backend_developer ────────────────────────────────┤
    ├──► frontend_developer ───────────────────────────────┤
    ├──► senior_engineer ──────────────────────────────────┤
    ├──► security_agent ───────────────────────────────────┤
    ├──► performance_agent ────────────────────────────────┤
    ├──► qa_agent ─────────────────────────────────────────┤
    ├──► devops_agent ─────────────────────────────────────┤
    ├──► document_agent ───────────────────────────────────┤
    └──► FINISH ──► END
"""
from __future__ import annotations

from langgraph.graph import StateGraph, END, START

from graphs.state import ProjectState
from graphs.debate_subgraph import debate_graph
from agents.product_manager import product_manager_node
from agents.analyst import analyst_node
from agents.architect import architect_node, architect_finalise_node
from agents.backend_developer import backend_developer_node
from agents.frontend_developer import frontend_developer_node
from agents.senior_engineer import senior_engineer_node
from agents.security_agent import security_agent_node
from agents.performance_agent import performance_agent_node
from agents.qa_agent import qa_agent_node
from agents.devops_agent import devops_agent_node
from agents.document_agent import document_agent_node
from agents.team_lead import team_lead_node
from config.settings import settings
from utils.logger import get_logger

log = get_logger(__name__)

# Maximum supervisor steps to prevent runaway graphs
MAX_STEPS = settings.max_supervisor_steps


# ─────────────────────────────────────────────────────────────────────────────
#  DEBATE WRAPPER NODE
#  Calls the debate subgraph and writes results back into ProjectState
# ─────────────────────────────────────────────────────────────────────────────

def debate_wrapper_node(state: ProjectState) -> dict:
    """Run the architecture debate subgraph and return results to the main graph."""
    from graphs.state import DebateState
    from langchain_core.messages import AIMessage

    log.info("[DebateWrapper] Starting architecture debate...")

    initial_proposal = ""
    if state.get("debate_proposals"):
        initial_proposal = state["debate_proposals"][0].get("content", "")

    debate_input: DebateState = {
        "messages": [],
        "topic": state.get("debate_topic") or "Architecture design",
        "proposal": initial_proposal,
        "critiques": [],
        "refined_proposal": None,
        "consensus_score": 0.0,
        "round": 0,
        "approved": False,
        "max_rounds": settings.max_debate_rounds,
        "consensus_threshold": settings.consensus_threshold,
    }

    final_debate_state = debate_graph.invoke(debate_input)

    approved = final_debate_state.get("approved", False)
    consensus_score = final_debate_state.get("consensus_score", 0.0)
    refined = final_debate_state.get("proposal", initial_proposal)

    # Collect all critiques for architect finalisation
    critiques = []
    for msg in final_debate_state.get("messages", []):
        if hasattr(msg, "name") and msg.name in ("security_critic", "performance_critic", "scalability_critic"):
            critiques.append({"agent": msg.name, "content": msg.content})

    log.info(
        "[DebateWrapper] Debate complete. approved=%s score=%.2f critiques=%d",
        approved, consensus_score, len(critiques),
    )

    return {
        "messages": [AIMessage(
            content=f"Architecture debate complete. Consensus: {consensus_score:.0%}. Approved: {approved}.",
            name="debate_wrapper",
        )],
        "debate_consensus_score": consensus_score,
        "debate_approved": approved,
        "debate_critiques": critiques,
        "debate_round": final_debate_state.get("round", 0),
        "last_agent_output": (
            f"[Debate] Consensus reached at {consensus_score:.0%} after "
            f"{final_debate_state.get('round', 0)} rounds."
        ),
        "progress_pct": 35.0,
        "next_agent": "architect_final",
    }


# ─────────────────────────────────────────────────────────────────────────────
#  SUPERVISOR ROUTING
# ─────────────────────────────────────────────────────────────────────────────

VALID_AGENTS = {
    "product_manager",
    "analyst",
    "architect",
    "debate",
    "architect_final",
    "backend_developer",
    "frontend_developer",
    "senior_engineer",
    "security_agent",
    "performance_agent",
    "qa_agent",
    "devops_agent",
    "document_agent",
    "FINISH",
}


def route_from_supervisor(state: ProjectState) -> str:
    """Route to the agent named in state.next_agent."""
    next_agent = state.get("next_agent") or "FINISH"
    if next_agent not in VALID_AGENTS:
        log.warning("Unknown agent '%s', routing to FINISH.", next_agent)
        return "FINISH"
    return next_agent


def route_after_architect(state: ProjectState) -> str:
    """After architect node: always go to debate."""
    return "debate"


def route_after_debate(state: ProjectState) -> str:
    """After debate: always finalise architecture."""
    return "architect_final"


def all_agents_report_to_supervisor(_state: ProjectState) -> str:
    return "supervisor"


# ─────────────────────────────────────────────────────────────────────────────
#  BUILD GRAPH
# ─────────────────────────────────────────────────────────────────────────────

def build_main_graph():
    """Compile and return the main SDLC graph."""
    workflow = StateGraph(ProjectState)

    # ── Register nodes ───────────────────────────────────────────────────────
    workflow.add_node("supervisor", team_lead_node)
    workflow.add_node("product_manager", product_manager_node)
    workflow.add_node("analyst", analyst_node)
    workflow.add_node("architect", architect_node)
    workflow.add_node("debate", debate_wrapper_node)
    workflow.add_node("architect_final", architect_finalise_node)
    workflow.add_node("backend_developer", backend_developer_node)
    workflow.add_node("frontend_developer", frontend_developer_node)
    workflow.add_node("senior_engineer", senior_engineer_node)
    workflow.add_node("security_agent", security_agent_node)
    workflow.add_node("performance_agent", performance_agent_node)
    workflow.add_node("qa_agent", qa_agent_node)
    workflow.add_node("devops_agent", devops_agent_node)
    workflow.add_node("document_agent", document_agent_node)

    # ── Entry point ───────────────────────────────────────────────────────────
    workflow.add_edge(START, "supervisor")

    # ── Supervisor routes to any agent ────────────────────────────────────────
    workflow.add_conditional_edges(
        "supervisor",
        route_from_supervisor,
        {
            "product_manager": "product_manager",
            "analyst": "analyst",
            "architect": "architect",
            "debate": "debate",
            "architect_final": "architect_final",
            "backend_developer": "backend_developer",
            "frontend_developer": "frontend_developer",
            "senior_engineer": "senior_engineer",
            "security_agent": "security_agent",
            "performance_agent": "performance_agent",
            "qa_agent": "qa_agent",
            "devops_agent": "devops_agent",
            "document_agent": "document_agent",
            "FINISH": END,
        },
    )

    # ── Architect always triggers debate ─────────────────────────────────────
    workflow.add_edge("architect", "debate")
    workflow.add_edge("debate", "architect_final")

    # ── All other agents report back to supervisor ────────────────────────────
    for agent_name in [
        "product_manager",
        "analyst",
        "architect_final",
        "backend_developer",
        "frontend_developer",
        "senior_engineer",
        "security_agent",
        "performance_agent",
        "qa_agent",
        "devops_agent",
        "document_agent",
    ]:
        workflow.add_edge(agent_name, "supervisor")

    return workflow.compile()


# Singleton compiled graph
main_graph = build_main_graph()
