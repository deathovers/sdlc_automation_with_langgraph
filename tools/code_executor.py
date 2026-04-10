"""Sandboxed code execution tool.

Supports two backends:
  - "local"  – subprocess execution with a timeout (for dev / offline use)
  - "e2b"    – E2B cloud sandbox (requires E2B_API_KEY)
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

from langchain_core.tools import tool
from config.settings import settings
from utils.logger import get_logger

log = get_logger(__name__)


class CodeExecutionResult:
    def __init__(
        self,
        stdout: str,
        stderr: str,
        exit_code: int,
        error: Optional[str] = None,
    ):
        self.stdout = stdout
        self.stderr = stderr
        self.exit_code = exit_code
        self.error = error
        self.success = exit_code == 0

    def __str__(self) -> str:
        parts = []
        if self.stdout:
            parts.append(f"STDOUT:\n{self.stdout}")
        if self.stderr:
            parts.append(f"STDERR:\n{self.stderr}")
        parts.append(f"Exit code: {self.exit_code}")
        return "\n".join(parts)


def _run_local(code: str, language: str = "python", timeout: int = 60) -> CodeExecutionResult:
    """Execute code in a local subprocess."""
    suffix = {"python": ".py", "javascript": ".js", "bash": ".sh"}.get(language, ".py")
    interpreter = {"python": sys.executable, "javascript": "node", "bash": "bash"}.get(
        language, sys.executable
    )

    with tempfile.NamedTemporaryFile(mode="w", suffix=suffix, delete=False) as f:
        f.write(code)
        tmp_path = f.name

    try:
        result = subprocess.run(
            [interpreter, tmp_path],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return CodeExecutionResult(
            stdout=result.stdout,
            stderr=result.stderr,
            exit_code=result.returncode,
        )
    except subprocess.TimeoutExpired:
        return CodeExecutionResult("", "Execution timed out.", 1, "timeout")
    except FileNotFoundError as exc:
        return CodeExecutionResult("", str(exc), 1, "interpreter_not_found")
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def _run_e2b(code: str, language: str = "python") -> CodeExecutionResult:
    """Execute code using E2B cloud sandbox."""
    try:
        from e2b_code_interpreter import Sandbox  # type: ignore

        with Sandbox(api_key=settings.e2b_api_key) as sbx:
            result = sbx.run_code(code)
            stdout = "\n".join(r.text for r in result.logs.stdout if r.text)
            stderr = "\n".join(r.text for r in result.logs.stderr if r.text)
            exit_code = 1 if result.error else 0
            if result.error:
                stderr += f"\n{result.error.name}: {result.error.value}"
            return CodeExecutionResult(stdout, stderr, exit_code)
    except ImportError:
        log.warning("e2b_code_interpreter not installed; falling back to local execution.")
        return _run_local(code, language)
    except Exception as exc:
        log.error("E2B execution failed: %s", exc)
        return CodeExecutionResult("", str(exc), 1, str(exc))


def execute_code(code: str, language: str = "python", timeout: int = 60) -> CodeExecutionResult:
    """Execute code using configured backend."""
    if settings.code_executor == "e2b" and settings.e2b_api_key:
        return _run_e2b(code, language)
    return _run_local(code, language, timeout)


# ─── LangChain Tool wrappers ─────────────────────────────────────────────────

@tool
def code_executor_tool(code: str, language: str = "python") -> str:
    """Execute a code snippet and return stdout/stderr/exit-code.

    Args:
        code: Source code to execute.
        language: Programming language (python | javascript | bash).
    """
    result = execute_code(code, language)
    return str(result)
