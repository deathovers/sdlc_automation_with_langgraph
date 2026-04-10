"""QA Agent node – generates tests, executes them, and gates deployment."""
from __future__ import annotations

import json
from langchain_core.messages import AIMessage

from config.prompts import QA_AGENT_SYSTEM
from config.settings import settings
from agents.base_agent import invoke_llm
from graphs.state import ProjectState
from tools.file_tools import write_multiple_files
from tools.test_runner import run_pytest
from utils.formatting import extract_json_block
from utils.logger import get_logger

log = get_logger(__name__)

STAGE = "qa_agent"
MIN_COVERAGE = 70  # Accept ≥70% (LLM writes stubs; real coverage determined by runner)


def qa_agent_node(state: ProjectState) -> dict:
    """Generate a comprehensive test suite, run it, and gate on results."""
    log.info("[QA] Generating and running tests...")

    code_summary = _build_code_summary(state)
    trd_excerpt = (state.get("trd") or "")[:1500]

    user_content = (
        f"Code to test:\n{code_summary}\n\n"
        f"TRD (acceptance criteria):\n{trd_excerpt}\n\n"
        "Generate a comprehensive test suite and output in JSON_QA block."
    )

    response = invoke_llm(system_prompt=QA_AGENT_SYSTEM, user_content=user_content)
    qa_data = extract_json_block(response, "JSON_QA") or {}

    test_files: dict[str, str] = qa_data.get("test_files", {})
    project_dir = state["project_dir"]

    # Write test files to disk
    if test_files:
        write_multiple_files(project_dir, test_files)
        log.info("[QA] Wrote %d test files.", len(test_files))

    # Run tests
    run_result = run_pytest(project_dir)
    passed = run_result.passed
    failed = run_result.failed
    coverage_str = run_result.coverage
    coverage_pct = _parse_coverage_pct(coverage_str)

    qa_approved = run_result.success and coverage_pct >= MIN_COVERAGE

    stage_status = dict(state.get("stage_status") or {})
    stage_status[STAGE] = "complete" if qa_approved else "failed"

    next_agent = "devops_agent" if qa_approved else "backend_developer"

    log.info("[QA] passed=%d failed=%d coverage=%s approved=%s", passed, failed, coverage_str, qa_approved)

    return {
        "messages": [AIMessage(content=response, name="qa_agent")],
        "test_files": test_files,
        "qa_report": {
            "passed": passed,
            "failed": failed,
            "coverage": coverage_str,
            "failures": qa_data.get("failures", []),
            "success": qa_approved,
        },
        "qa_approved": qa_approved,
        "stage_status": stage_status,
        "current_stage": STAGE,
        "last_agent_output": (
            f"[QA] Tests: {passed} passed, {failed} failed. Coverage: {coverage_str}. "
            f"{'APPROVED' if qa_approved else 'FAILED'}."
        ),
        "progress_pct": 84.0,
        "next_agent": next_agent,
    }


def _build_code_summary(state: ProjectState) -> str:
    code_files = state.get("code_files") or {}
    if not code_files:
        return "No code files yet."
    lines = []
    total = 0
    for path, content in code_files.items():
        if total > 4000:
            lines.append("... (truncated)")
            break
        lines.append(f"### {path}\n```\n{content[:400]}\n```")
        total += len(content[:400])
    return "\n\n".join(lines)


def _parse_coverage_pct(coverage_str: str) -> int:
    import re
    m = re.search(r"(\d+)%", coverage_str)
    return int(m.group(1)) if m else 0
