"""Security Agent node – OWASP review and gate."""
from __future__ import annotations

from langchain_core.messages import AIMessage

from config.prompts import SECURITY_AGENT_SYSTEM
from agents.base_agent import invoke_llm
from graphs.state import ProjectState
from utils.formatting import extract_json_block
from utils.logger import get_logger

log = get_logger(__name__)

STAGE = "security_agent"


def security_agent_node(state: ProjectState) -> dict:
    """Run OWASP-focused security review of the code and architecture."""
    log.info("[Security] Running security gate...")

    # Gather artifacts to review
    code_snippet = _build_code_review_context(state)
    arch_text = (state.get("architecture") or {}).get("adr_text", "No architecture doc.")[:2000]

    user_content = (
        f"Architecture:\n{arch_text}\n\n"
        f"Code to review (excerpts):\n{code_snippet}\n\n"
        "Perform a comprehensive OWASP Top 10 security review. "
        "Output a JSON_SECURITY block with your verdict and findings."
    )

    response = invoke_llm(
        system_prompt=SECURITY_AGENT_SYSTEM,
        user_content=user_content,
    )

    sec_data = extract_json_block(response, "JSON_SECURITY") or {}
    verdict: str = sec_data.get("verdict", "BLOCKED")
    critical: list = sec_data.get("critical_issues", [])
    risk_score: float = float(sec_data.get("risk_score", 10))

    stage_status = dict(state.get("stage_status") or {})

    if verdict == "APPROVED" and not critical:
        stage_status[STAGE] = "complete"
        approved = True
        next_agent = "performance_agent"
        log.info("[Security] APPROVED. Risk score: %.1f", risk_score)
    else:
        stage_status[STAGE] = "failed"
        approved = False
        next_agent = "backend_developer"  # Fix security issues
        log.warning("[Security] BLOCKED. %d critical issues.", len(critical))

    return {
        "messages": [AIMessage(content=response, name="security_agent")],
        "security_report": {
            "verdict": verdict,
            "risk_score": risk_score,
            "critical_issues": critical,
            "high_issues": sec_data.get("high_issues", []),
            "remediations": sec_data.get("remediations", []),
        },
        "security_approved": approved,
        "stage_status": stage_status,
        "current_stage": STAGE,
        "last_agent_output": (
            f"[Security] {verdict}. Risk score: {risk_score}/10. "
            f"{len(critical)} critical issues."
        ),
        "progress_pct": 72.0,
        "next_agent": next_agent,
    }


def _build_code_review_context(state: ProjectState) -> str:
    code_files = state.get("code_files") or {}
    if not code_files:
        return "No code files available yet."
    excerpts = []
    # Prioritise auth/security-related files
    priority_keywords = ["auth", "login", "password", "token", "user", "session", "db", "model"]
    sorted_files = sorted(
        code_files.items(),
        key=lambda kv: any(kw in kv[0].lower() for kw in priority_keywords),
        reverse=True,
    )
    total_chars = 0
    for path, content in sorted_files[:10]:
        if total_chars > 4000:
            break
        snippet = content[:600]
        excerpts.append(f"### {path}\n```\n{snippet}\n```")
        total_chars += len(snippet)
    return "\n\n".join(excerpts)
