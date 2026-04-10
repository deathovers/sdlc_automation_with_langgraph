"""Performance Agent node – bottleneck analysis and gate."""
from __future__ import annotations

from langchain_core.messages import AIMessage

from config.prompts import PERFORMANCE_AGENT_SYSTEM
from agents.base_agent import invoke_llm
from graphs.state import ProjectState
from utils.formatting import extract_json_block
from utils.logger import get_logger

log = get_logger(__name__)

STAGE = "performance_agent"


def performance_agent_node(state: ProjectState) -> dict:
    """Analyse the code and architecture for performance issues."""
    log.info("[Performance] Running performance gate...")

    arch_text = (state.get("architecture") or {}).get("adr_text", "")[:2000]
    code_snippet = _build_code_review_context(state)

    user_content = (
        f"Architecture:\n{arch_text}\n\n"
        f"Code excerpts:\n{code_snippet}\n\n"
        "Analyse for performance bottlenecks. Output a JSON_PERFORMANCE block with your verdict."
    )

    response = invoke_llm(
        system_prompt=PERFORMANCE_AGENT_SYSTEM,
        user_content=user_content,
    )

    perf_data = extract_json_block(response, "JSON_PERFORMANCE") or {}
    verdict: str = perf_data.get("verdict", "APPROVED")
    bottlenecks: list = perf_data.get("bottlenecks", [])

    # Only block on critical bottlenecks (if no bottlenecks, approve)
    critical_bottlenecks = [b for b in bottlenecks if "critical" in b.lower()]
    approved = verdict == "APPROVED" or not critical_bottlenecks

    stage_status = dict(state.get("stage_status") or {})
    stage_status[STAGE] = "complete" if approved else "failed"

    next_agent = "qa_agent" if approved else "backend_developer"

    log.info("[Performance] %s. %d bottlenecks.", verdict, len(bottlenecks))

    return {
        "messages": [AIMessage(content=response, name="performance_agent")],
        "performance_report": {
            "verdict": verdict,
            "estimated_rps": perf_data.get("estimated_rps", 0),
            "bottlenecks": bottlenecks,
            "recommendations": perf_data.get("recommendations", []),
        },
        "performance_approved": approved,
        "stage_status": stage_status,
        "current_stage": STAGE,
        "last_agent_output": (
            f"[Performance] {verdict}. {len(bottlenecks)} bottlenecks found."
        ),
        "progress_pct": 78.0,
        "next_agent": next_agent,
    }


def _build_code_review_context(state: ProjectState) -> str:
    code_files = state.get("code_files") or {}
    if not code_files:
        return "No code files available."
    # Focus on route/view/query heavy files
    priority_kw = ["route", "view", "query", "service", "handler", "controller"]
    sorted_files = sorted(
        code_files.items(),
        key=lambda kv: any(kw in kv[0].lower() for kw in priority_kw),
        reverse=True,
    )
    excerpts, total = [], 0
    for path, content in sorted_files[:8]:
        if total > 3500:
            break
        snippet = content[:500]
        excerpts.append(f"### {path}\n```\n{snippet}\n```")
        total += len(snippet)
    return "\n\n".join(excerpts)
