"""Document Agent node – produces/updates all project documentation."""
from __future__ import annotations

from langchain_core.messages import AIMessage

from config.prompts import DOCUMENT_AGENT_SYSTEM
from agents.base_agent import invoke_llm
from graphs.state import ProjectState
from tools.file_tools import write_multiple_files
from tools.git_tools import git_commit
from utils.formatting import extract_json_block
from utils.logger import get_logger

log = get_logger(__name__)

STAGE = "document_agent"


def document_agent_node(state: ProjectState) -> dict:
    """Generate full project documentation suite."""
    log.info("[DocAgent] Generating documentation...")

    arch = state.get("architecture") or {}
    tech_stack = arch.get("tech_stack", {})
    tech_spec = state.get("tech_spec") or {}
    qa_report = state.get("qa_report") or {}

    user_content = (
        f"Project: {state.get('project_name', 'Unknown')}\n"
        f"Requirement: {state.get('project_requirement', '')[:500]}\n\n"
        f"Architecture:\n{arch.get('adr_text', '')[:2000]}\n\n"
        f"Mermaid diagram: {arch.get('mermaid_diagram', '')[:500]}\n\n"
        f"API endpoints (count): {len(tech_spec.get('api_endpoints', []))}\n\n"
        f"QA coverage: {qa_report.get('coverage', 'N/A')}\n\n"
        f"Files in project: {list((state.get('code_files') or {}).keys())[:20]}\n\n"
        "Generate complete documentation in the JSON_DOCS block."
    )

    response = invoke_llm(system_prompt=DOCUMENT_AGENT_SYSTEM, user_content=user_content)
    docs_data = extract_json_block(response, "JSON_DOCS") or {}
    doc_files: dict[str, str] = docs_data.get("files", {})

    project_dir = state["project_dir"]

    if doc_files:
        write_multiple_files(project_dir, doc_files)
        log.info("[DocAgent] Wrote %d documentation files.", len(doc_files))
        try:
            git_commit(project_dir, "docs: generate complete project documentation")
        except Exception as exc:
            log.warning("Git commit failed: %s", exc)

    # Merge docs into existing documentation
    existing_docs = dict(state.get("documentation") or {})
    existing_docs.update(doc_files)

    stage_status = dict(state.get("stage_status") or {})
    stage_status[STAGE] = "complete"

    return {
        "messages": [AIMessage(content=response, name="document_agent")],
        "documentation": existing_docs,
        "stage_status": stage_status,
        "current_stage": STAGE,
        "last_agent_output": (
            f"[DocAgent] {len(doc_files)} documentation files generated."
        ),
        "progress_pct": 100.0,
        "next_agent": "FINISH",
    }
