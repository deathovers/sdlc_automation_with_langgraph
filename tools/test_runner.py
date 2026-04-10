"""Test runner tool – discovers and runs pytest inside the project directory."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Optional

from langchain_core.tools import tool
from utils.logger import get_logger

log = get_logger(__name__)


class TestRunResult:
    def __init__(
        self,
        passed: int,
        failed: int,
        errors: int,
        output: str,
        exit_code: int,
        coverage: Optional[str] = None,
    ):
        self.passed = passed
        self.failed = failed
        self.errors = errors
        self.output = output
        self.exit_code = exit_code
        self.coverage = coverage or "N/A"
        self.success = exit_code == 0

    def to_dict(self) -> dict:
        return {
            "passed": self.passed,
            "failed": self.failed,
            "errors": self.errors,
            "coverage": self.coverage,
            "success": self.success,
            "exit_code": self.exit_code,
        }

    def __str__(self) -> str:
        status = "PASS" if self.success else "FAIL"
        return (
            f"[{status}] passed={self.passed} failed={self.failed} "
            f"errors={self.errors} coverage={self.coverage}\n{self.output}"
        )


def run_pytest(project_dir: str, test_path: Optional[str] = None, timeout: int = 120) -> TestRunResult:
    """Run pytest in the project directory.

    Args:
        project_dir: Root directory of the project.
        test_path: Optional sub-path (e.g., "tests/"). Runs all tests if None.
        timeout: Max execution time in seconds.
    """
    base = Path(project_dir)
    if not base.exists():
        return TestRunResult(0, 0, 1, f"Project directory not found: {project_dir}", 1)

    cmd = [sys.executable, "-m", "pytest", "-v", "--tb=short", "--no-header"]
    if test_path:
        cmd.append(str(base / test_path))
    else:
        cmd.append(str(base))

    # Add coverage if possible
    cmd.extend(["--cov", str(base), "--cov-report", "term-missing"])

    try:
        result = subprocess.run(
            cmd,
            cwd=str(base),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        output = result.stdout + result.stderr

        passed = _count(output, r"(\d+) passed")
        failed = _count(output, r"(\d+) failed")
        errors = _count(output, r"(\d+) error")
        coverage = _extract_coverage(output)

        return TestRunResult(
            passed=passed,
            failed=failed,
            errors=errors,
            output=output[-4000:],  # keep last 4k chars
            exit_code=result.returncode,
            coverage=coverage,
        )
    except subprocess.TimeoutExpired:
        return TestRunResult(0, 0, 1, "Test run timed out.", 1)
    except Exception as exc:
        return TestRunResult(0, 0, 1, str(exc), 1)


def _count(text: str, pattern: str) -> int:
    import re
    m = re.search(pattern, text)
    return int(m.group(1)) if m else 0


def _extract_coverage(text: str) -> str:
    import re
    m = re.search(r"TOTAL\s+.*?(\d+)%", text)
    return f"{m.group(1)}%" if m else "N/A"


# ─── LangChain Tool wrapper ───────────────────────────────────────────────────

@tool
def test_runner_tool(project_dir: str, test_path: str = "") -> str:
    """Run the project's test suite using pytest.

    Args:
        project_dir: Absolute path to the project directory.
        test_path: Optional sub-path to run a subset of tests.
    """
    result = run_pytest(project_dir, test_path or None)
    return str(result)
