"""DevOps Agent node – Dockerise, generate docker-compose, produce deployment guide."""
from __future__ import annotations

from langchain_core.messages import AIMessage

from config.prompts import DEVOPS_AGENT_SYSTEM
from agents.base_agent import invoke_llm
from graphs.state import ProjectState
from tools.file_tools import write_multiple_files
from tools.git_tools import git_commit
from utils.formatting import extract_json_block
from utils.logger import get_logger

log = get_logger(__name__)

STAGE = "devops_agent"


def devops_agent_node(state: ProjectState) -> dict:
    """Create Docker files, docker-compose, and deployment guide."""
    log.info("[DevOps] Creating deployment artifacts...")

    arch = state.get("architecture") or {}
    tech_stack = arch.get("tech_stack", {})
    arch_text = arch.get("adr_text", "")[:2000]

    # Summarise code structure for DevOps
    code_structure = _summarise_structure(state)

    user_content = (
        f"Architecture:\n{arch_text}\n\n"
        f"Tech stack: {tech_stack}\n\n"
        f"Project structure:\n{code_structure}\n\n"
        "Create production-grade Docker configuration and deployment docs. "
        "Output everything in JSON_DEVOPS block."
    )

    response = invoke_llm(system_prompt=DEVOPS_AGENT_SYSTEM, user_content=user_content)
    devops_data = extract_json_block(response, "JSON_DEVOPS") or {}

    files: dict[str, str] = devops_data.get("files", {})
    project_dir = state["project_dir"]

    if files:
        write_multiple_files(project_dir, files)
        log.info("[DevOps] Wrote %d Docker/config files.", len(files))
        try:
            git_commit(project_dir, "chore: add Docker and deployment configuration")
        except Exception as exc:
            log.warning("Git commit failed: %s", exc)

    deployment_status = devops_data.get("deployment_status", "SUCCESS")

    stage_status = dict(state.get("stage_status") or {})
    stage_status[STAGE] = "complete"

    return {
        "messages": [AIMessage(content=response, name="devops_agent")],
        "docker_files": files,
        "stage_status": stage_status,
        "current_stage": STAGE,
        "last_agent_output": (
            f"[DevOps] {deployment_status}. {len(files)} deployment files created."
        ),
        "progress_pct": 90.0,
        "next_agent": "document_agent",
    }


def _summarise_structure(state: ProjectState) -> str:
    code_files = state.get("code_files") or {}
    docker_files = state.get("docker_files") or {}
    all_files = list(code_files.keys()) + list(docker_files.keys())
    if not all_files:
        return "No files yet."
    return "\n".join(f"  {f}" for f in sorted(all_files)[:40])
