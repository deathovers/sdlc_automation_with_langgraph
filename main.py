#!/usr/bin/env python3
"""AgenticDevAgency – CLI entry point.

Usage:
    # Run the Streamlit web UI (recommended):
    streamlit run ui/app.py

    # Or run a project directly from the command line:
    python main.py --name "Todo App" --requirement "Build a REST API todo app with FastAPI"
"""
from __future__ import annotations

import argparse
import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from config.settings import settings
from database.db import init_db
from graphs.state import initial_state
from graphs.main_graph import main_graph
from utils.logger import get_logger

log = get_logger("main")


def run_project(name: str, requirement: str) -> None:
    """Run a project through the full SDLC pipeline and print results."""
    init_db()

    project_id = str(uuid.uuid4())[:8]
    project_dir = str(settings.projects_path / project_id)
    Path(project_dir).mkdir(parents=True, exist_ok=True)

    log.info("Starting project '%s' (ID: %s)", name, project_id)
    log.info("Project directory: %s", project_dir)

    state = initial_state(
        project_id=project_id,
        project_name=name,
        requirement=requirement,
        project_dir=project_dir,
    )

    try:
        from rich.console import Console
        from rich.panel import Panel
        from rich.progress import Progress, SpinnerColumn, TextColumn
        console = Console()
        _use_rich = True
    except ImportError:
        console = None
        _use_rich = False

    print(f"\n{'='*60}")
    print(f"  AgenticDevAgency – Building: {name}")
    print(f"{'='*60}\n")

    final_state = None
    step_count = 0

    for event in main_graph.stream(state, stream_mode="values"):
        final_state = event
        step_count += 1
        stage = event.get("current_stage", "")
        pct = event.get("progress_pct", 0)
        last_output = event.get("last_agent_output", "")
        print(f"[{pct:5.1f}%] {stage}: {last_output}")

    if not final_state:
        log.error("No state produced.")
        sys.exit(1)

    print(f"\n{'='*60}")
    print(f"  Project complete! Files saved to: {project_dir}")
    print(f"  Steps taken: {step_count}")
    print(f"{'='*60}\n")

    code_files = final_state.get("code_files") or {}
    docs = final_state.get("documentation") or {}
    print(f"  Code files:  {len(code_files)}")
    print(f"  Doc files:   {len(docs)}")
    print(f"  QA passed:   {final_state.get('qa_approved', False)}")
    print(f"  Sec passed:  {final_state.get('security_approved', False)}")
    print(f"  Perf passed: {final_state.get('performance_approved', False)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="AgenticDevAgency CLI")
    parser.add_argument("--name", default="My Project", help="Project name")
    parser.add_argument(
        "--requirement",
        default="",
        help="High-level project requirement",
    )
    parser.add_argument(
        "--ui",
        action="store_true",
        help="Launch the Streamlit web UI instead",
    )
    args = parser.parse_args()

    if args.ui:
        import subprocess
        subprocess.run([sys.executable, "-m", "streamlit", "run", "ui/app.py"], check=True)
        return

    if not args.requirement:
        # Interactive mode
        print("AgenticDevAgency – Autonomous AI Software Team\n")
        name = input("Project name: ").strip() or "My Project"
        print("Enter your project requirement (press Enter twice to finish):")
        lines = []
        while True:
            line = input()
            if line == "" and lines and lines[-1] == "":
                break
            lines.append(line)
        requirement = "\n".join(lines).strip()
        if not requirement:
            print("No requirement provided. Exiting.")
            sys.exit(1)
    else:
        name = args.name
        requirement = args.requirement

    run_project(name, requirement)


if __name__ == "__main__":
    main()
