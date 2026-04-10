# AgenticDevAgency – Comprehensive Documentation

**Version**: 1.0  
**Date**: April 2026  
**Status**: Production-Ready  

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Architecture & System Design](#architecture--system-design)
3. [Core Components](#core-components)
4. [Multi-Agent System](#multi-agent-system)
5. [Workflow & Orchestration](#workflow--orchestration)
6. [State Management](#state-management)
7. [Tools & Utilities](#tools--utilities)
8. [Configuration](#configuration)
9. [Installation & Deployment](#installation--deployment)
10. [API Reference](#api-reference)
11. [Development Guide](#development-guide)
12. [Troubleshooting](#troubleshooting)

---

## Project Overview

### Mission

**AgenticDevAgency** is a fully autonomous AI software engineering team built on **LangGraph** that transforms a single user requirement into a production-ready software project. It eliminates human involvement in the entire Software Development Lifecycle (SDLC) by orchestrating 12+ specialized AI agents through a structured workflow graph.

### Key Features

- **Full SDLC Automation**: PRD → TRD → Architecture → Code → Tests → Security → Performance → DevOps → Docs
- **Multi-Agent Debate**: Architecture decisions are refined through structured multi-agent consensus debate
- **Quality Gates**: Security (OWASP), Performance, QA, and Review gates block progress until standards are met
- **Sandboxed Execution**: Code execution via subprocess or E2B cloud sandbox prevents malicious execution
- **Persistent Storage**: SQLite database tracks all projects and their artifacts
- **Streamlit Web UI**: Real-time live stream of the SDLC process with code viewer, diagrams, and progress tracking
- **Git Integration**: Automatic commit messages using conventional commit format
- **Vector Memory**: Long-term memory via ChromaDB for agent knowledge retention

### Target Users

- **DevOps Teams**: Rapid prototyping and boilerplate generation
- **Startups**: Fast MVP development with minimal human oversight
- **Research**: Multi-agent LLM orchestration and SDLC automation research
- **Education**: Teaching SDLC concepts through observable AI agents

---

## Architecture & System Design

### High-Level System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      Web UI (Streamlit)                         │
│  ┌─────────────┐  ┌──────────────┐  ┌─────────────────────┐    │
│  │ New Project │  │ Project Hist │  │ Settings / Config   │    │
│  └─────────────┘  └──────────────┘  └─────────────────────┘    │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                ┌──────────▼───────────┐
                │  LangGraph Main SDLC │
                │      StateGraph      │
                └──────────┬───────────┘
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
        ▼                  ▼                  ▼
    ┌────────┐      ┌──────────────┐   ┌──────────────┐
    │ Agents │      │ Debate Graph │   │ Agent Tools  │
    │ (12+)  │      │  (Subgraph)  │   │ (Code Exec)  │
    └────────┘      └──────────────┘   └──────────────┘
        │                  │                  │
        └──────────────────┼──────────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
        ▼                  ▼                  ▼
    ┌────────┐      ┌──────────────┐   ┌──────────────┐
    │Database│      │ Git Repo     │   │ File System  │
    │(SQLite)│      │(Projects)    │   │ (Generated)  │
    └────────┘      └──────────────┘   └──────────────┘
```

### Data Flow

1. **User Input** → Web UI or CLI
2. **Project State Initialization** → ProjectState TypedDict with empty fields
3. **LangGraph Stream** → Main graph processes state through supervisor routing
4. **Agent Execution** → Each agent modifies state, adds messages, updates stage status
5. **Debate Trigger** → Architect proposal → Debate subgraph (parallel critics)
6. **Quality Gates** → Security/Performance/QA verdict blocks or approves progress
7. **Output Generation** → Code files, tests, docker, docs written to `./projects/<id>/`
8. **Database Persistence** → Project state saved to SQLite after each stage

### Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| **LangGraph StateGraph** | Provides built-in streaming, message history, conditional routing |
| **Debate Subgraph** | Isolated consensus-building for architecture (reusable pattern) |
| **TypedDict State** | Type-safe state with auto-completion; LangGraph requirement |
| **Persistent Database** | Track project history, enable UI project browsing |
| **Sandbox Code Execution** | Prevents malicious code from damaging host; timeout protection |
| **Vector Memory (Optional)** | Allows agents to reference past solutions; fallback to in-memory search |
| **Streaming API** | Real-time progress reporting for UI; human monitoring |

---

## Core Components

### 1. State Management (`graphs/state.py`)

#### ProjectState

The central immutable data structure passed through the graph:

```python
class ProjectState(TypedDict):
    # Core conversation
    messages: list[BaseMessage]  # LangChain message history
    
    # Project metadata
    project_id: str              # UUID[:8]
    project_name: str            # User-provided name
    project_requirement: str     # Original user requirement
    project_dir: str             # Absolute path to generated project
    
    # Artifacts (produced by agents)
    prd: Optional[str]           # Product Requirements Document (Markdown)
    user_stories: Optional[list] # Parsed user stories [US-001, US-002, ...]
    trd: Optional[str]           # Technical Requirements Document
    tech_spec: Optional[dict]    # {"api_endpoints": [...], "data_models": [...]}
    architecture: Optional[dict] # {"tech_stack": {...}, "mermaid_diagram": "..."}
    code_files: dict[str, str]   # {filepath: content}
    test_files: dict[str, str]   # {filepath: content}
    docker_files: dict[str, str] # {Dockerfile, docker-compose.yml}
    documentation: dict[str, str]# {README.md, API_DOCS.md, ...}
    
    # Workflow control
    current_stage: str           # Active stage name
    stage_status: dict           # per-stage completion tracking
    next_agent: Optional[str]    # Routing target
    
    # Debate state
    debate_topic: Optional[str]
    debate_proposals: list[dict]
    debate_critiques: list[dict]
    debate_consensus_score: float  # 0.0–1.0
    debate_round: int
    debate_approved: bool
    
    # Quality gates
    review_verdict: Optional[str]
    security_report: Optional[dict]
    performance_report: Optional[dict]
    qa_report: Optional[dict]
    security_approved: bool
    performance_approved: bool
    qa_approved: bool
    review_approved: bool
    
    # Error recovery
    current_errors: Optional[list[str]]
    retry_count: int
    error_history: Optional[list[str]]
    
    # Progress tracking (UI)
    last_agent_output: Optional[str]
    progress_pct: float  # 0–100
```

**Key Property**: Immutability enforced by TypedDict + LangGraph's message reducer (`add_messages`)

#### DebateState

Embedded debate subgraph state:

```python
class DebateState(TypedDict):
    messages: list[BaseMessage]
    topic: str
    proposal: Optional[str]     # Current proposal from proposer
    critiques: list[str]        # Accumulated critic messages
    refined_proposal: Optional[str]
    consensus_score: float
    round: int
    approved: bool
    max_rounds: int
    consensus_threshold: float
```

---

### 2. Graph Orchestration (`graphs/main_graph.py`)

#### Main SDLC Graph

Built using LangGraph's `StateGraph`:

```python
workflow = StateGraph(ProjectState)

# Register 14 nodes
workflow.add_node("supervisor", team_lead_node)
workflow.add_node("product_manager", product_manager_node)
workflow.add_node("analyst", analyst_node)
workflow.add_node("architect", architect_node)
workflow.add_node("debate", debate_wrapper_node)
# ... (8 more)

# Add edges
workflow.add_edge(START, "supervisor")
workflow.add_conditional_edges("supervisor", route_from_supervisor, {...})
workflow.add_edge("architect", "debate")
workflow.add_edge("debate", "architect_final")
# ... (all others report back to supervisor)
```

**Routing Logic**:
- Supervisor reads `state["next_agent"]` and routes conditionally
- All agents (except architect) report to supervisor (loop for flexibility)
- Architect → Debate → Architect_final form a linear subgraph
- Graph terminates when supervisor routes to END

#### Execution Flow

```
START
  │
  ▼
[Supervisor: eval state, route next agent]
  │
  ├─→ PM → Analyst → Architect → [DEBATE] → Architect_final → [SUPERVISOR]
  │                                   │
  │                                   └→ Security Critic (parallel)
  │                                   └→ Perf Critic (parallel)
  │                                   └→ Scale Critic (parallel)
  │                                   └→ Judge (consensus)
  │                                   └→ loop if score < threshold
  │
  ├─→ Backend Dev → [tests, retry] → [SUPERVISOR]
  ├─→ Frontend Dev → [SUPERVISOR]
  ├─→ Senior Engineer (PR review) → [SUPERVISOR]
  ├─→ Security Agent (gate) → [SUPERVISOR]
  ├─→ Performance Agent (gate) → [SUPERVISOR]
  ├─→ QA Agent (tests, gate) → [SUPERVISOR]
  ├─→ DevOps Agent (Docker) → [SUPERVISOR]
  ├─→ Document Agent (docs) → [SUPERVISOR]
  └─→ FINISH
      │
      ▼
      END
```

---

### 3. Debate Subgraph (`graphs/debate_subgraph.py`)

#### Architecture Debate Loop

Multi-round consensus building on architecture decisions:

```
Round 1:
  Proposer (Architect) → Initial proposal
    │
    ├─→ Security Critic → Critique 1
    ├─→ Perf Critic     → Critique 2
    ├─→ Scale Critic    → Critique 3
    │
    └─→ Judge → consensus_score, approved?
                  │
                  ├─ YES (score ≥ 0.85 or max_rounds reached) → END
                  └─ NO → Round 2
                           Proposer refines based on critiques → ...
```

#### Key Parameters

| Parameter | Default | Role |
|-----------|---------|------|
| `max_rounds` | 5 | Max iterations before forced approval |
| `consensus_threshold` | 0.85 | Minimum score for auto-approval |
| `debate_temperature` | 0.7 | LLM creativity (critics are more creative) |

#### Debate Nodes

1. **proposer_node**: Refines architecture based on critiques (higher creativity = 0.7 temp)
2. **security_critic_node**: OWASP Top 10 review
3. **performance_critic_node**: Bottleneck & scalability review
4. **scalability_critic_node**: 10x stress-test review
5. **consensus_judge_node**: Parses LLM JSON verdict, increments round, checks if done

---

## Multi-Agent System

### Agent Roster & Responsibilities

#### 1. **Team Lead** (Supervisor)
- **File**: `agents/team_lead.py`
- **Role**: Orchestrator & router
- **Input**: ProjectState with current artifacts and stage status
- **Output**: `next_agent` decision + progress percentage
- **Logic**:
  - Evaluates `stage_status` to identify what's complete vs. pending
  - Routes sequentially: PM → Analyst → Architect → (others)
  - Enforces quality gate ordering (Security before Performance before QA)
  - Detects runaway loops; forces FINISH if `retry_count` exceeds threshold
- **Trigger**: Always active (entry point); loops after each agent

#### 2. **Product Manager**
- **File**: `agents/product_manager.py`
- **Prompt**: `config/prompts.PRODUCT_MANAGER_SYSTEM`
- **Input**: `project_requirement`
- **Output**: `prd` (Markdown), `user_stories` (JSON list)
- **Logic**:
  - Extracts functional & non-functional requirements
  - Creates 10–15 user stories in Gherkin format (AS A ... I WANT ... SO THAT ...)
  - Identifies NFRs (concurrency, latency, uptime)
  - Outputs PRD + JSON user stories block
- **Temperature**: 0.2 (deterministic)

#### 3. **Analyst**
- **File**: `agents/analyst.py`
- **Prompt**: `config/prompts.ANALYST_SYSTEM`
- **Input**: `prd`
- **Output**: `trd` (Markdown), `tech_spec` (JSON: api_endpoints, data_models, integrations)
- **Logic**:
  - Converts user stories into technical tasks
  - Designs data models (entities, relationships)
  - Specifies API endpoints (method, path, request/response schema)
  - Lists edge cases and error handling requirements
  - Outputs TRD + JSON spec
- **Temperature**: 0.2

#### 4. **Architect**
- **File**: `agents/architect.py`
- **Prompt**: `config/prompts.ARCHITECT_SYSTEM`
- **Input**: `trd`
- **Output**: `debate_proposals` (initial proposal), then (after debate) `architecture`
- **Logic**:
  - Proposes 3 tech stack options with pros/cons scoring
  - Initial proposal triggers debate subgraph
  - After debate: refines ADR based on all critiques
  - Outputs Architecture Decision Record (ADR) + JSON tech_stack, components, mermaid_diagram
- **Debate Integration**: Proposer node in debate subgraph (can refine up to 5 rounds)
- **Temperature**: 0.2 base, 0.7 in debate

#### 5. **Backend Developer**
- **File**: `agents/backend_developer.py`
- **Prompt**: `config/prompts.BACKEND_DEVELOPER_SYSTEM`
- **Input**: `trd`, `architecture`
- **Output**: `code_files`, `test_files`
- **Logic**:
  - Designs file structure (models, routes, services)
  - Implements REST API endpoints with input validation
  - Writes pytest unit & integration tests (target >90% coverage)
  - Runs tests via `test_runner.py` in subprocess
  - On failure: asks LLM to fix code; retries up to `max_code_fix_attempts` times
  - Commits to git with conventional message (feat: implement backend)
- **Temperature**: 0.2

#### 6. **Frontend Developer**
- **File**: `agents/frontend_developer.py`
- **Prompt**: `config/prompts.FRONTEND_DEVELOPER_SYSTEM`
- **Input**: `trd`, `architecture`, backend API spec
- **Output**: `code_files` (JS/TS/React/Vue)
- **Logic**:
  - Generates SPA UI using framework specified by architect
  - Implements components, pages, routing
  - Calls backend API endpoints with fetch/axios
  - Writes component tests (Jest/Vitest)
  - Same test-retry loop as backend developer
- **Skips**: If `architecture.tech_stack.frontend` is "none" or "API only"

#### 7. **Senior Engineer** (PR Reviewer)
- **File**: `agents/senior_engineer.py`
- **Prompt**: `config/prompts.SENIOR_ENGINEER_SYSTEM`
- **Input**: Last code diff (via `git_diff()`)
- **Output**: `review_verdict` (APPROVED | CHANGES_REQUESTED), `review_comments`
- **Logic**:
  - Reviews for correctness, security, performance, maintainability
  - Checks error handling, test coverage, API contract
  - Verdict: APPROVED → move to security gate; CHANGES_REQUESTED → send back to dev
- **Temperature**: 0.2

#### 8. **Security Agent**
- **File**: `agents/security_agent.py`
- **Prompt**: `config/prompts.SECURITY_AGENT_SYSTEM`
- **Input**: Code excerpts, architecture
- **Output**: `security_report` (verdict: APPROVED | BLOCKED, critical/high issues, remediations)
- **Logic**:
  - OWASP Top 10 checklist: A01–A10 (SQL injection, XSS, CSRF, auth bypass, etc.)
  - Secrets scanning (no hardcoded API keys)
  - Rate limiting, CORS, input validation review
  - Blocks on critical issues; documents remediations
  - Gates downstream progress
- **Temperature**: 0.2

#### 9. **Performance Agent**
- **File**: `agents/performance_agent.py`
- **Prompt**: `config/prompts.PERFORMANCE_AGENT_SYSTEM`
- **Input**: Code excerpts, architecture
- **Output**: `performance_report` (verdict, estimated_rps, bottlenecks, recommendations)
- **Logic**:
  - N+1 query detection
  - Missing indexes, missing caching layers
  - Synchronous blocking calls that should be async
  - Unbounded growth, unbounded loops
  - Estimates requests-per-second capacity under load
  - Blocks on critical bottlenecks
- **Temperature**: 0.2

#### 10. **QA Agent**
- **File**: `agents/qa_agent.py`
- **Prompt**: `config/prompts.QA_AGENT_SYSTEM`
- **Input**: Code files, `trd` acceptance criteria
- **Output**: `qa_report` (passed, failed, coverage %), `test_files`
- **Logic**:
  - Generates comprehensive test suite (unit, integration, E2E, edge cases)
  - Writes pytest tests
  - Executes `run_pytest()` in sandbox
  - Gates on ≥70% coverage AND zero critical failures
  - Reports failures back to developer for fixes
- **Temperature**: 0.2

#### 11. **DevOps Agent**
- **File**: `agents/devops_agent.py`
- **Prompt**: `config/prompts.DEVOPS_AGENT_SYSTEM`
- **Input**: Final code, architecture tech stack
- **Output**: `docker_files` (Dockerfile, docker-compose.yml, .env.example, DEPLOYMENT.md)
- **Logic**:
  - Multi-stage Docker build to minimize image size
  - Non-root user for security
  - Health check endpoints
  - Docker-compose wires all services (app, db, cache)
  - Produces deployment guide with local & cloud deployment steps
- **Temperature**: 0.2

#### 12. **Document Agent**
- **File**: `agents/document_agent.py`
- **Prompt**: `config/prompts.DOCUMENT_AGENT_SYSTEM`
- **Input**: All artifacts (PRD, TRD, code, tests, docker, architecture)
- **Output**: `documentation` (README, API_DOCS, ARCHITECTURE, TESTING, DEPLOYMENT, CONTRIBUTING)
- **Logic**:
  - Generates every doc a new dev needs
  - Code examples are copy-paste runnable
  - Diagrams rendered via Mermaid
  - Maintains changelog section
- **Temperature**: 0.2

#### 13. **Security Critic** (Debate only)
- **Prompt**: `config/prompts.SECURITY_AGENT_SYSTEM` (reused)
- **Role**: Debate participant attacking architecture for OWASP risks
- **Temperature**: 0.7 (more creative/aggressive)
- **Output**: Critique message → added to `debate_critiques`

#### 14. **Performance Critic** (Debate only)
- **Prompt**: `config/prompts.PERFORMANCE_AGENT_SYSTEM`
- **Role**: Debate participant challenging scalability
- **Temperature**: 0.7

#### 15. **Scalability Critic** (Debate only)
- **Prompt**: `config/prompts.SCALABILITY_CRITIC_SYSTEM`
- **Role**: Debate participant stress-testing for 10x traffic
- **Temperature**: 0.7

---

## Workflow & Orchestration

### SDLC Pipeline Stages

| Stage | Agent | Duration | Output | Gate |
|-------|-------|----------|--------|------|
| 1 | Product Manager | ~30s | PRD + User Stories | None |
| 2 | Analyst | ~30s | TRD + Tech Spec | None |
| 3 | Architect | ~60s | Initial proposal | Quality: Debate consensus |
| 3b | Debate (5 rounds max) | ~300s | Refined architecture | Consensus ≥ 0.85 |
| 4 | Backend Dev | ~120s + test retries | Code + Tests | Tests ≥90% pass + coverage ≥70% |
| 5 | Frontend Dev | ~90s | UI Code + Tests | Skip if API-only |
| 6 | Senior Engineer | ~30s | PR Review | Verdict: APPROVED or REJECTED |
| 7 | Security Agent | ~30s | Security Report | Verdict: APPROVED or BLOCKED; critical issues block |
| 8 | Performance Agent | ~30s | Performance Report | Verdict: APPROVED or BLOCKED; critical issues block |
| 9 | QA Agent | ~60s + test runs | Test Suite + Report | Coverage ≥ 70%, zero critical failures |
| 10 | DevOps Agent | ~30s | Docker + Deploy Docs | Success status |
| 11 | Document Agent | ~30s | Full Docs Suite | Complete |
| 12 | FINISH | — | Project + Database entry | — |

**Total Estimated Time**: 5–15 minutes depending on LLM and test complexity

### Supervisor Routing Algorithm

```python
def team_lead_node(state: ProjectState) -> dict:
    # 1. Build state summary (current stage, stage_status, approvals)
    state_summary = _build_state_summary(state)
    
    # 2. Invoke supervisor LLM with prompt
    response = invoke_llm(TEAM_LEAD_SYSTEM, state_summary)
    
    # 3. Parse routing decision from JSON response
    routing = extract_json_block(response, None)
    
    # 4. Update state
    return {
        "next_agent": routing.get("next_agent"),
        "progress_pct": STAGE_PROGRESS.get(next_agent),
        ...
    }
```

**Supervisor Decision Logic**:
- If `stage_status["product_manager"] != "complete"` → route to product_manager
- Else if `stage_status["analyst"] != "complete"` → route to analyst
- Else if debate needed → route to architect (which triggers debate)
- Else if security not approved → stay on backend (fix) OR move to security_agent (gate)
- Else if performance not approved → move to performance_agent
- Else if qa not approved → move to qa_agent
- Else if devops not done → move to devops_agent
- Else if docs not done → move to document_agent
- Else → FINISH

---

## State Management

### State Immutability & Message History

**LangGraph Pattern**:
```python
from typing import Annotated
from langgraph.graph.message import add_messages

class ProjectState(TypedDict):
    messages: Annotated[list, add_messages]  # Reducer for messages
```

**Why?**: Messages are appended (never modified). Reducer ensures proper accumulation across graph invocations.

### State Updates

Each agent returns a **partial dict**:
```python
def my_agent_node(state: ProjectState) -> dict:
    # Compute something
    new_value = compute()
    
    # Return updates (not full state)
    return {
        "messages": [AIMessage(content=..., name="my_agent")],
        "some_field": new_value,
        "next_agent": "next_agent_name",
    }
```

**LangGraph merges** returned dict into state automatically. Only keys in returned dict are updated.

### Database Persistence

After each agent completes, state is saved to SQLite:

```python
def save_project_state(state: ProjectState) -> None:
    with get_session() as session:
        project = session.get(Project, state["project_id"])
        if not project:
            project = Project(id=state["project_id"], ...)
            session.add(project)
        
        # Update fields
        project.name = state.get("project_name")
        project.progress_pct = state.get("progress_pct")
        project.prd = state.get("prd")
        # ... (all key fields)
        
        session.commit()
```

**When?**: After supervisor decision (optionally after each agent for auto-save).

---

## Tools & Utilities

### Tool Stack

All tools are exposed as **LangChain tools** via `@tool` decorator:

```python
from langchain_core.tools import tool

@tool
def my_tool(arg1: str) -> str:
    """Tool docstring (shown to LLM)."""
    return result
```

### 1. Code Executor (`tools/code_executor.py`)

**Purpose**: Sandbox execution of Python/JavaScript/Bash code

**Backends**:
- **Local**: Subprocess with timeout (dev/offline)
- **E2B**: Cloud sandbox (requires API key, safer)

**API**:
```python
def execute_code(code: str, language: str = "python", timeout: int = 60) -> CodeExecutionResult:
    """Execute code, return stdout/stderr/exit_code."""
```

**Security**:
- Timeout protection (default 60s)
- Subprocess isolation
- Tempfile cleanup
- No shell injection (args are not shell-escaped; passed as list)

### 2. Git Tools (`tools/git_tools.py`)

**Operations**:
- `git_commit(project_dir, message, files)` → commit hash
- `git_diff(project_dir, base="HEAD~1")` → unified diff
- `git_create_branch(project_dir, branch_name)` → new branch
- `git_log(project_dir, max_count=10)` → commit history

**Implementation**: GitPython wrapper; auto-initializes repo if needed

### 3. File Tools (`tools/file_tools.py`)

**Operations**:
- `write_file(project_dir, relative_path, content)` → writes to disk
- `read_file(project_dir, relative_path)` → reads content
- `list_files(project_dir)` → all files in project
- `write_multiple_files(project_dir, {path: content, ...})` → batch write

**Safety**: Path normalization prevents directory traversal

### 4. Search Tools (`tools/search_tools.py`)

**Provider**: SerpAPI (requires API key)

**API**:
```python
def web_search(query: str, num_results: int = 5) -> str:
    """Search web, return formatted results."""
```

**Fallback**: Returns stub message if not configured

### 5. Test Runner (`tools/test_runner.py`)

**Purpose**: Run pytest and report results

**API**:
```python
def run_pytest(project_dir: str, test_path: Optional[str] = None, timeout: int = 120) -> TestRunResult:
    """Run pytest, return passed/failed/coverage."""
```

**Metrics Extracted**:
- Passed count
- Failed count
- Error count
- Coverage percentage
- Last 4KB of output

**Exit Code**: 0 = all pass; 1 = failures

### Utility Functions (`utils/formatting.py`)

**JSON Extraction**:
```python
def extract_json_block(text: str, tag: str) -> Optional[dict | list]:
    """Extract JSON from ---{TAG}--- ... ---END_JSON--- markers."""
```

**Thinking Tags**:
```python
def extract_thinking(text: str) -> str:
    """Extract content from <thinking>...</thinking> tags."""

def strip_thinking(text: str) -> str:
    """Remove thinking tags from LLM output."""
```

**Output Formatting**:
```python
def truncate(text: str, max_chars: int = 2000) -> str:
    """Truncate long text with ellipsis."""

def safe_json_dumps(obj: Any) -> str:
    """JSON dump with fallback to str()."""
```

---

## Configuration

### Environment Variables

**File**: `.env` (loaded via `pydantic_settings.BaseSettings`)

```bash
# ── LLM Provider ──
LLM_PROVIDER=anthropic                    # anthropic | openai
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
ANTHROPIC_MODEL=claude-sonnet-4-5        # Default
OPENAI_MODEL=gpt-4o                      # Default
LLM_TEMPERATURE=0.2                      # Default (deterministic)
DEBATE_TEMPERATURE=0.7                   # Default (creative)
MAX_TOKENS=8192

# ── Code Execution ──
CODE_EXECUTOR=local                      # local | e2b
E2B_API_KEY=...                          # If using e2b

# ── Web Search ──
SEARCH_PROVIDER=none                     # serpapi | none
SERPAPI_API_KEY=...                      # If using serpapi

# ── Database & Files ──
DATABASE_URL=sqlite:///./agency.db       # SQLite or PostgreSQL
PROJECTS_BASE_DIR=./projects             # Where projects are generated

# ── Agent Behavior ──
MAX_DEBATE_ROUNDS=5
CONSENSUS_THRESHOLD=0.85
MAX_CODE_FIX_ATTEMPTS=3
MAX_SUPERVISOR_STEPS=50

# ── Logging ──
LOG_LEVEL=INFO                           # INFO | DEBUG | WARNING
```

### Settings Class

**File**: `config/settings.py`

```python
class Settings(BaseSettings):
    llm_provider: str = Field("anthropic", alias="LLM_PROVIDER")
    anthropic_api_key: str = Field("", alias="ANTHROPIC_API_KEY")
    # ... (all above + computed properties)
    
    @property
    def active_model(self) -> str:
        """Current LLM model name."""
        if self.llm_provider == "anthropic":
            return self.anthropic_model
        return self.openai_model
    
    @property
    def projects_path(self) -> Path:
        """Create and return projects directory."""
        p = Path(self.projects_base_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

settings = Settings()  # Singleton
```

**Usage**: `from config.settings import settings`

### System Prompts

**File**: `config/prompts.py`

All 12+ agent system prompts defined as module-level constants:
- `COMMON_PREFIX` — injected into every agent prompt
- `TEAM_LEAD_SYSTEM`
- `PRODUCT_MANAGER_SYSTEM`
- ... (10 more)
- `DEBATE_JUDGE_SYSTEM`

**Pattern**:
```python
AGENT_SYSTEM = COMMON_PREFIX.format(ROLE="...") + """
You are [agent role].
Your goals:
- Goal 1
- Goal 2

OUTPUT FORMAT:
---JSON_EXAMPLE---
{...}
---END_JSON---
"""
```

**Why COMMON_PREFIX?**: Ensures all agents share context (tools available, quality standards, output formats).

---

## Installation & Deployment

### Prerequisites

- **Python 3.11+**
- **LLM API Key** (Anthropic or OpenAI)
- **Git** (for version control)
- **Docker** (optional, for containerization)

### Local Installation

```bash
# 1. Clone/navigate to project
cd "langchain _dev_automation"

# 2. Create virtual environment
python -m venv .venv
source .venv/bin/activate  # macOS/Linux
# or
.venv\Scripts\activate     # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy env template
cp .env.example .env

# 5. Edit .env with your API keys
# ANTHROPIC_API_KEY=sk-ant-...
# or
# OPENAI_API_KEY=sk-...

# 6. Initialize database
python -c "from database.db import init_db; init_db()"

# 7. Run Streamlit UI
streamlit run ui/app.py

# Or run CLI
python main.py --name "My Project" --requirement "Build a todo app"
```

### Docker Deployment

```bash
# Build image
docker build -t agentic-dev-agency:latest .

# Run container
docker run -p 8501:8501 \
  -e ANTHROPIC_API_KEY=sk-ant-... \
  -v ~/projects:/app/projects \
  -v ~/data:/app/data \
  agentic-dev-agency:latest

# Or use docker-compose
docker-compose up --build
```

**docker-compose.yml Features**:
- Multi-stage build (builder → runtime)
- Non-root user (agency:agency)
- Health checks (curl to /_stcore/health)
- Volume mounts for persistence
- Environment variable injection
- Port 8501 exposure

### Cloud Deployment Options

#### Option 1: Fly.io
```bash
fly launch              # Initialize
fly deploy             # Deploy
fly logs              # View logs
```

#### Option 2: Render
- Connect GitHub repo
- Deploy from web dashboard
- Environment variables via dashboard

#### Option 3: AWS (ECS + Fargate)
```bash
aws ecs create-cluster --cluster-name agency
aws ecs register-task-definition --cli-input-json file://task-def.json
aws ecs create-service --cluster agency --task-definition agency-task:1
```

---

## API Reference

### Core Functions

#### Graph Invocation

```python
from graphs.main_graph import main_graph
from graphs.state import initial_state

# Initialize state
state = initial_state(
    project_id="abc123",
    project_name="My Project",
    requirement="Build a todo app with FastAPI",
    project_dir="/tmp/projects/abc123"
)

# Stream execution
for event in main_graph.stream(state, stream_mode="values"):
    print(f"Progress: {event['progress_pct']}%")
    print(f"Last output: {event['last_agent_output']}")
    # Process each state value as it's produced
```

#### CLI Usage

```bash
# Interactive
python main.py

# Batch
python main.py \
  --name "Todo App" \
  --requirement "Build a FastAPI todo app with JWT auth"

# Web UI
python main.py --ui
```

#### Database API

```python
from database import save_project_state, load_project, list_projects, delete_project
from graphs.state import initial_state

# Save state
save_project_state(state)

# Load project
project = load_project("abc123")
print(project.prd)
print(project.code_files)

# List all projects
for proj in list_projects():
    print(f"{proj.id}: {proj.name} ({proj.status})")

# Delete project
delete_project("abc123")
```

#### Tool APIs

```python
from tools import (
    code_executor_tool,
    git_tool,
    file_writer_tool,
    file_reader_tool,
    web_search_tool,
    test_runner_tool,
)

# Code execution
result = code_executor_tool(code="print('Hello')", language="python")

# Git operations
git_tool(action="commit", project_dir="/tmp/proj", message="feat: new feature")
git_tool(action="diff", project_dir="/tmp/proj")

# File operations
file_writer_tool(project_dir="/tmp/proj", file_path="src/main.py", content="...")
file_reader_tool(project_dir="/tmp/proj", file_path="src/main.py")

# Testing
test_runner_tool(project_dir="/tmp/proj", test_path="tests/")

# Search
web_search_tool(query="python best practices")
```

#### LLM Invocation

```python
from agents.base_agent import invoke_llm, get_llm

# Direct invocation
response = invoke_llm(
    system_prompt="You are a helpful assistant.",
    user_content="What is 2+2?",
    temperature=0.5,  # Optional
    chat_history=[...]  # Optional
)

# Get LLM instance directly
llm = get_llm(temperature=0.2)
from langchain_core.messages import HumanMessage, SystemMessage
response = llm.invoke([
    SystemMessage(content="You are a poet."),
    HumanMessage(content="Write a haiku.")
])
```

---

## Development Guide

### Adding a New Agent

**Step 1**: Create system prompt in `config/prompts.py`

```python
MY_AGENT_SYSTEM = COMMON_PREFIX.format(ROLE="Your Role") + """
You are responsible for...

OUTPUT FORMAT:
---JSON_MYOUTPUT---
{...}
---END_JSON---
"""
```

**Step 2**: Create agent node in `agents/my_agent.py`

```python
from langchain_core.messages import AIMessage
from config.prompts import MY_AGENT_SYSTEM
from agents.base_agent import invoke_llm
from graphs.state import ProjectState
from utils.formatting import extract_json_block

STAGE = "my_agent"

def my_agent_node(state: ProjectState) -> dict:
    """Your agent's logic."""
    log.info("[MyAgent] Starting...")
    
    # Build context from state
    context = state.get("some_field", "")
    
    # Invoke LLM
    response = invoke_llm(
        system_prompt=MY_AGENT_SYSTEM,
        user_content=f"Context: {context}"
    )
    
    # Parse output
    data = extract_json_block(response, "JSON_MYOUTPUT") or {}
    
    # Update state
    stage_status = dict(state.get("stage_status") or {})
    stage_status[STAGE] = "complete"
    
    return {
        "messages": [AIMessage(content=response, name="my_agent")],
        "some_output_field": data.get("result"),
        "stage_status": stage_status,
        "current_stage": STAGE,
        "last_agent_output": "...",
        "progress_pct": 50.0,
        "next_agent": "next_agent_name",
    }
```

**Step 3**: Register in `agents/__init__.py`

```python
from agents.my_agent import my_agent_node
```

**Step 4**: Add node and edges to `graphs/main_graph.py`

```python
workflow.add_node("my_agent", my_agent_node)
workflow.add_edge("previous_agent", "my_agent")
workflow.add_edge("my_agent", "supervisor")
```

**Step 5**: Update Team Lead routing in `agents/team_lead.py` if needed

### Extending the Debate Subgraph

To add a new debate participant (e.g., "Accessibility Critic"):

**Step 1**: Create node in `graphs/debate_subgraph.py`

```python
def accessibility_critic_node(state: DebateState) -> dict:
    """Review for accessibility compliance."""
    critique = invoke_llm(
        system_prompt=ACCESSIBILITY_CRITIC_SYSTEM,
        user_content=f"Proposal: {state.get('proposal')}"
    )
    current_critiques = list(state.get("critiques") or [])
    current_critiques.append(f"[Accessibility Critic]: {critique}")
    return {
        "messages": [AIMessage(content=critique, name="accessibility_critic")],
        "critiques": current_critiques,
    }
```

**Step 2**: Add node and edges

```python
workflow.add_node("accessibility_critic", accessibility_critic_node)
workflow.add_edge("security_critic", "accessibility_critic")
workflow.add_edge("accessibility_critic", "performance_critic")
```

### Modifying LLM Model

**For Anthropic**:
```bash
# In .env:
LLM_PROVIDER=anthropic
ANTHROPIC_MODEL=claude-3-opus-20250219  # Update model name
```

**For OpenAI**:
```bash
LLM_PROVIDER=openai
OPENAI_MODEL=gpt-4-turbo
```

The factory in `agents/base_agent.get_llm()` handles initialization automatically.

### Testing Agents Locally

```python
# tests/test_agents.py
from graphs.state import initial_state, ProjectState
from agents.product_manager import product_manager_node

def test_product_manager():
    state: ProjectState = initial_state(
        project_id="test1",
        project_name="Test Project",
        requirement="Build a calculator",
        project_dir="/tmp/test1"
    )
    
    result = product_manager_node(state)
    
    assert result["prd"] is not None
    assert "user_stories" in result
    assert len(result["user_stories"]) > 0
```

### Debugging

**Enable Debug Logging**:
```bash
LOG_LEVEL=DEBUG python main.py
```

**Inspect Graph Execution**:
```python
from langgraph.graph import StateGraph
# LangGraph prints node transitions to stderr

# Or manually stream and log:
for event in main_graph.stream(state, stream_mode="values"):
    print(f"[{event['current_stage']}] {event['last_agent_output']}")
    print(f"Messages: {len(event['messages'])}")
```

**Save Intermediate States**:
```python
import json
from pathlib import Path

for event in main_graph.stream(state):
    Path(f"state_{event['current_stage']}.json").write_text(
        json.dumps(event, default=str, indent=2)
    )
```

---

## Troubleshooting

### Common Issues

#### Issue: "ANTHROPIC_API_KEY not found"

**Solution**:
```bash
# Ensure .env exists and is in the right directory
echo "ANTHROPIC_API_KEY=sk-ant-..." > .env

# Or set as environment variable
export ANTHROPIC_API_KEY=sk-ant-...
python main.py
```

#### Issue: "ModuleNotFoundError: No module named 'langchain'"

**Solution**:
```bash
# Reinstall dependencies
pip install --upgrade -r requirements.txt

# Or create fresh venv
rm -rf .venv
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

#### Issue: "Port 8501 already in use"

**Solution**:
```bash
# Run on different port
streamlit run ui/app.py --server.port=8502

# Or kill process
lsof -i :8501
kill -9 <PID>
```

#### Issue: "Database locked" (SQLite)

**Solution**:
```python
# SQLite is single-write; if multiple processes access simultaneously:
# 1. Increase timeout:
engine = create_engine(
    "sqlite:///./agency.db",
    connect_args={"timeout": 30}
)

# 2. Switch to PostgreSQL for production:
DATABASE_URL=postgresql://user:pass@localhost/agency
```

#### Issue: Code execution times out

**Solution**:
```bash
# Increase timeout:
CODE_EXECUTOR_TIMEOUT=300  # 5 minutes
python main.py

# Or use E2B for more resources:
CODE_EXECUTOR=e2b
E2B_API_KEY=...
```

#### Issue: Low test coverage reported

**Ensure pytest-cov is installed**:
```bash
pip install pytest-cov
```

**Check pytest.ini**:
```ini
[pytest]
addopts = --cov=src --cov-report=term-missing --cov-report=html
```

### Performance Tips

| Issue | Solution |
|-------|----------|
| Slow LLM responses | Use faster model (gpt-4-turbo vs gpt-4o) or lower `max_tokens` |
| High memory usage | Reduce `max_debate_rounds` from 5 to 3 |
| Slow file writes | Use Docker volume mounts instead of local FS |
| Database bottleneck | Switch to PostgreSQL; add indexes on `project_id`, `status` |

### Logging & Monitoring

**View Logs**:
```bash
LOG_LEVEL=DEBUG python main.py | tee run.log

# Or tail in another terminal
tail -f run.log
```

**Metrics to Track**:
- Average SDLC pipeline time
- Agent success rate per stage
- Debate rounds per project
- Test coverage average
- Security/Performance gate pass rate

**Enable Structured Logging**:
```python
from pythonjsonlogger import jsonlogger
# (integration in utils/logger.py if needed)
```

---

## Summary

**AgenticDevAgency** is a production-ready, fully autonomous AI software team. It:

✅ **Orchestrates 12+ agents** through a LangGraph state machine  
✅ **Debates architecture** with consensus-building subgraph  
✅ **Enforces quality gates** (security, performance, QA)  
✅ **Generates production code** with tests and Docker  
✅ **Persists everything** to SQLite for history and replay  
✅ **Streams live progress** via Streamlit web UI  
✅ **Is extensible** — easily add new agents or debate participants  

Use this documentation to understand, extend, and deploy the system.

---

**Last Updated**: April 7, 2026  
**Maintainer**: Jitendra  
**License**: MIT
