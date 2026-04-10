"""Shared state type definition for the entire AgenticDevAgency graph."""
from __future__ import annotations

from typing import Annotated, Any, Optional
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages


# ─────────────────────────────────────────────────────────────────────────────
#  MAIN PROJECT STATE
# ─────────────────────────────────────────────────────────────────────────────

class StageStatus(TypedDict, total=False):
    product_manager: str      # pending | in_progress | complete | failed
    analyst: str
    architect: str
    backend_developer: str
    frontend_developer: str
    senior_engineer: str
    security_agent: str
    performance_agent: str
    qa_agent: str
    devops_agent: str
    document_agent: str


class TestResults(TypedDict, total=False):
    passed: int
    failed: int
    coverage: str
    failures: list[dict]


class SecurityReport(TypedDict, total=False):
    verdict: str            # APPROVED | BLOCKED
    risk_score: float
    critical_issues: list[str]
    high_issues: list[str]
    remediations: list[dict]


class PerformanceReport(TypedDict, total=False):
    verdict: str            # APPROVED | BLOCKED
    estimated_rps: int
    bottlenecks: list[str]
    recommendations: list[str]


class ArchitectureSpec(TypedDict, total=False):
    tech_stack: dict
    components: list[dict]
    mermaid_diagram: str
    adr_text: str


class ProjectState(TypedDict):
    # ── Core conversation ───────────────────────────────────────────────────
    messages: Annotated[list, add_messages]

    # ── Project metadata ────────────────────────────────────────────────────
    project_id: str
    project_name: str
    project_requirement: str
    project_dir: str

    # ── Artifacts produced by agents ────────────────────────────────────────
    prd: Optional[str]                         # Product Requirements Document
    user_stories: Optional[list[dict]]         # Parsed user stories
    trd: Optional[str]                         # Technical Requirements Document
    tech_spec: Optional[dict]                  # Parsed JSON spec from TRD
    architecture: Optional[ArchitectureSpec]   # Architecture Decision Record
    code_files: Optional[dict[str, str]]       # filepath -> content
    test_files: Optional[dict[str, str]]       # filepath -> content
    docker_files: Optional[dict[str, str]]     # filepath -> content
    documentation: Optional[dict[str, str]]    # filename -> content

    # ── Workflow control ────────────────────────────────────────────────────
    current_stage: str                         # active stage name
    stage_status: StageStatus                  # per-stage status tracking
    next_agent: Optional[str]                  # supervisor routing target

    # ── Debate state ────────────────────────────────────────────────────────
    debate_topic: Optional[str]
    debate_proposals: Optional[list[dict]]
    debate_critiques: Optional[list[dict]]
    debate_consensus_score: float
    debate_round: int
    debate_approved: bool

    # ── Quality gates ───────────────────────────────────────────────────────
    review_verdict: Optional[str]              # APPROVED | CHANGES_REQUESTED
    review_comments: Optional[list[dict]]
    security_report: Optional[SecurityReport]
    performance_report: Optional[PerformanceReport]
    qa_report: Optional[TestResults]

    # ── Aggregate gate booleans ─────────────────────────────────────────────
    security_approved: bool
    performance_approved: bool
    qa_approved: bool
    review_approved: bool

    # ── Error recovery ───────────────────────────────────────────────────────
    current_errors: Optional[list[str]]
    retry_count: int
    error_history: Optional[list[str]]

    # ── Streaming / UI ───────────────────────────────────────────────────────
    last_agent_output: Optional[str]           # human-readable last output
    progress_pct: float                        # 0-100


# ─────────────────────────────────────────────────────────────────────────────
#  DEBATE SUBGRAPH STATE  (separate, embedded into ProjectState when running)
# ─────────────────────────────────────────────────────────────────────────────

class DebateState(TypedDict):
    messages: Annotated[list, add_messages]
    topic: str
    proposal: Optional[str]
    critiques: list[str]
    refined_proposal: Optional[str]
    consensus_score: float
    round: int
    approved: bool
    max_rounds: int
    consensus_threshold: float


# ─────────────────────────────────────────────────────────────────────────────
#  DEFAULT STATE FACTORY
# ─────────────────────────────────────────────────────────────────────────────

def initial_state(
    project_id: str,
    project_name: str,
    requirement: str,
    project_dir: str,
) -> ProjectState:
    """Return a freshly initialised ProjectState."""
    return ProjectState(
        messages=[],
        project_id=project_id,
        project_name=project_name,
        project_requirement=requirement,
        project_dir=project_dir,
        prd=None,
        user_stories=None,
        trd=None,
        tech_spec=None,
        architecture=None,
        code_files=None,
        test_files=None,
        docker_files=None,
        documentation=None,
        current_stage="product_manager",
        stage_status={},
        next_agent="product_manager",
        debate_topic=None,
        debate_proposals=None,
        debate_critiques=None,
        debate_consensus_score=0.0,
        debate_round=0,
        debate_approved=False,
        review_verdict=None,
        review_comments=None,
        security_report=None,
        performance_report=None,
        qa_report=None,
        security_approved=False,
        performance_approved=False,
        qa_approved=False,
        review_approved=False,
        current_errors=None,
        retry_count=0,
        error_history=None,
        last_agent_output=None,
        progress_pct=0.0,
    )
