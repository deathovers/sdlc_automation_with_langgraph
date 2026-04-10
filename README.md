# AgenticDevAgency 🤖

> **A fully autonomous AI software engineering team that builds production-ready software from a single sentence.**

AgenticDevAgency is a **LangGraph**-powered multi-agent framework that replaces every human role in the Software Development Lifecycle (SDLC). You describe a project; the AI team debates, designs, codes, tests, secures, and deploys it.

---

## Architecture Overview

```
User Requirement
       │
       ▼
 ┌─────────────┐
 │ Team Lead   │  ← Supervisor / Orchestrator (LangGraph StateGraph)
 └──────┬──────┘
        │ routes to each agent in sequence
        ▼
 ┌──────────────────────────────────────────────────────────────┐
 │  SDLC Pipeline                                               │
 │                                                              │
 │  📋 PM Agent → 🔍 Analyst → 🏗️ Architect ──────────────────┐ │
 │                                         ▼                   │ │
 │                               ┌──────────────────┐          │ │
 │                               │  Debate Subgraph │          │ │
 │                               │  ┌─────────────┐ │          │ │
 │                               │  │  Proposer   │ │          │ │
 │                               │  │  ↓          │ │          │ │
 │                               │  │  Security   │ │          │ │
 │                               │  │  Perf       │ │          │ │
 │                               │  │  Scalability│ │          │ │
 │                               │  │  ↓          │ │          │ │
 │                               │  │  Judge      │ │          │ │
 │                               │  └─────────────┘ │          │ │
 │                               └──────────────────┘          │ │
 │                                         │                   │ │
 │  🖥️ Backend Dev ← ← ← ← ← ← ← ← ← ← ←┘                   │ │
 │  🎨 Frontend Dev                                             │ │
 │  🔬 Senior Engineer (PR Review)                              │ │
 │  🔒 Security Gate ──────────────────── block on issues      │ │
 │  ⚡ Performance Gate ────────────────── block on issues     │ │
 │  🧪 QA Gate ─────────────────────────── ≥70% coverage req   │ │
 │  🐳 DevOps (Dockerfile + docker-compose)                     │ │
 │  📚 Documentation                                            │ │
 └──────────────────────────────────────────────────────────────┘
        │
        ▼
  Working project in ./projects/<id>/
```

---

## Agent Roster

| Agent | Role | Trigger |
|---|---|---|
| **Team Lead** | Supervisor / orchestrator | Always active |
| **Product Manager** | PRD + user stories | Stage 1 |
| **Analyst** | TRD + API spec | Stage 2 |
| **Architect** | ADR + tech stack | Stage 3 |
| **Security Critic** | OWASP debate | Architecture debate |
| **Performance Critic** | Bottleneck debate | Architecture debate |
| **Scalability Critic** | Scale debate | Architecture debate |
| **Backend Developer** | Code + tests | Stage 4 |
| **Frontend Developer** | UI implementation | Stage 5 |
| **Senior Engineer** | PR review | Stage 6 |
| **Security Agent** | OWASP gate | Stage 7 |
| **Performance Agent** | Perf gate | Stage 8 |
| **QA Agent** | Test suite + gate | Stage 9 |
| **DevOps Agent** | Docker + deploy | Stage 10 |
| **Document Agent** | All docs | Stage 11 |

---

## Quick Start

### 1. Prerequisites

- Python 3.11+
- An LLM API key (Anthropic Claude or OpenAI GPT-4o)

### 2. Installation

```bash
# Clone / navigate to the project
cd "langchain _dev_automation"

# Create and activate a virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configuration

```bash
# Copy the example env file
cp .env.example .env

# Edit .env and add your API key
# For Anthropic (recommended):
ANTHROPIC_API_KEY=sk-ant-...
LLM_PROVIDER=anthropic

# For OpenAI:
OPENAI_API_KEY=sk-...
LLM_PROVIDER=openai
```

### 4. Run the Web UI (Streamlit)

```bash
streamlit run ui/app.py
```

Open **http://localhost:8501**, enter your project requirement, and watch the team work live.

### 5. Run from CLI

```bash
# Interactive mode
python main.py

# Or pass arguments directly
python main.py --name "Todo API" --requirement "Build a FastAPI todo app with SQLite, JWT auth, and full CRUD"

# Launch web UI from CLI
python main.py --ui
```

---

## Docker Deployment

```bash
# Build and start
docker-compose up --build

# Open http://localhost:8501
```

---

## Project Output

Each generated project is saved to `./projects/<project_id>/` and contains:

```
projects/<id>/
├── main.py            (or relevant entry point)
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── tests/
│   └── test_*.py
├── README.md
├── API_DOCS.md
├── ARCHITECTURE.md
├── TESTING.md
└── DEPLOYMENT.md
```

You can also download a ZIP directly from the Streamlit UI after generation.

---

## Configuration Reference

| Variable | Default | Description |
|---|---|---|
| `LLM_PROVIDER` | `anthropic` | `anthropic` or `openai` |
| `ANTHROPIC_API_KEY` | — | Your Anthropic API key |
| `ANTHROPIC_MODEL` | `claude-sonnet-4-5` | Model name |
| `OPENAI_API_KEY` | — | Your OpenAI API key |
| `OPENAI_MODEL` | `gpt-4o` | Model name |
| `CODE_EXECUTOR` | `local` | `local` or `e2b` (cloud sandbox) |
| `E2B_API_KEY` | — | E2B API key (if using E2B) |
| `MAX_DEBATE_ROUNDS` | `5` | Max architecture debate rounds |
| `CONSENSUS_THRESHOLD` | `0.85` | Debate consensus score (0–1) |
| `MAX_CODE_FIX_ATTEMPTS` | `3` | Max test-fix iterations |
| `DATABASE_URL` | SQLite | Persistence DB URL |
| `PROJECTS_BASE_DIR` | `./projects` | Where generated projects go |

---

## Project Structure

```
langchain _dev_automation/
├── main.py                        # CLI entry point
├── requirements.txt
├── .env.example
├── Dockerfile
├── docker-compose.yml
│
├── config/
│   ├── settings.py                # Pydantic settings (env vars)
│   └── prompts.py                 # All 12 agent system prompts
│
├── graphs/
│   ├── state.py                   # ProjectState + DebateState TypedDicts
│   ├── main_graph.py              # Main LangGraph SDLC orchestration
│   └── debate_subgraph.py         # Reusable multi-agent debate loop
│
├── agents/
│   ├── base_agent.py              # LLM factory + invoke helpers
│   ├── product_manager.py
│   ├── analyst.py
│   ├── architect.py
│   ├── backend_developer.py
│   ├── frontend_developer.py
│   ├── senior_engineer.py
│   ├── security_agent.py
│   ├── performance_agent.py
│   ├── qa_agent.py
│   ├── devops_agent.py
│   ├── document_agent.py
│   └── team_lead.py
│
├── tools/
│   ├── code_executor.py           # Sandboxed Python/JS execution
│   ├── git_tools.py               # GitPython wrapper
│   ├── file_tools.py              # File read/write
│   ├── search_tools.py            # Web search (SerpAPI)
│   └── test_runner.py             # Pytest runner
│
├── memory/
│   └── vector_store.py            # ChromaDB long-term memory
│
├── database/
│   ├── models.py                  # SQLAlchemy Project model
│   ├── db.py                      # Engine + session
│   └── repository.py              # CRUD operations
│
└── ui/
    ├── app.py                     # Streamlit multi-page app
    ├── components/
    │   ├── agent_chat.py          # Live agent chat feed
    │   ├── code_viewer.py         # Syntax-highlighted code view
    │   ├── diagram_viewer.py      # Mermaid diagram renderer
    │   └── progress_tracker.py    # SDLC pipeline progress
    └── pages/
        ├── new_project.py         # New project + live streaming
        ├── project_history.py     # Browse past projects
        └── settings_page.py       # Configure LLM + agents
```

---

## How the Debate Works

The architecture debate is a **LangGraph subgraph** that runs before any code is written:

1. **Proposer (Architect)** proposes 3 tech stack options with scoring.
2. **Security Critic** attacks every choice for OWASP risks.
3. **Performance Critic** challenges scalability and bottlenecks.
4. **Scalability Critic** stress-tests for 10x traffic scenarios.
5. **Consensus Judge** (LLM) scores consensus 0.0–1.0.
6. Loop back to Proposer for revision if score < threshold.
7. Stop when consensus ≥ 0.85 or max rounds reached.

---

## Security Notes

- No secrets are ever hardcoded — all credentials are environment variables.
- Code execution uses a subprocess sandbox with timeouts (or E2B cloud sandbox).
- The Security Agent checks every artifact against the full OWASP Top 10.
- Generated Dockerfiles use multi-stage builds and non-root users.

---

## Extending the System

**Adding a new agent:**
1. Write a system prompt in `config/prompts.py`.
2. Create `agents/your_agent.py` with a `your_agent_node(state) -> dict` function.
3. Register it in `agents/__init__.py`.
4. Add it as a node in `graphs/main_graph.py` and wire up the routing.

**Swapping the LLM:**
Set `LLM_PROVIDER` and the corresponding key/model in `.env`. The factory in `agents/base_agent.py` handles the rest.

---

## License

MIT
