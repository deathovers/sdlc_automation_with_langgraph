"""Output parsing utilities shared across agent nodes."""
from __future__ import annotations

import json
import re
from typing import Any, Optional


def extract_json_block(text: str, tag: str) -> Optional[dict | list]:
    """Extract a JSON block enclosed in ---{TAG}--- ... ---END_JSON--- markers."""
    pattern = rf"---{re.escape(tag)}---\s*(.*?)\s*---END_JSON---"
    match = re.search(pattern, text, re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group(1))
    except json.JSONDecodeError:
        return None


def extract_thinking(text: str) -> str:
    """Extract content inside <thinking> tags."""
    match = re.search(r"<thinking>(.*?)</thinking>", text, re.DOTALL)
    return match.group(1).strip() if match else ""


def strip_thinking(text: str) -> str:
    """Remove <thinking> tags and their content from LLM output."""
    return re.sub(r"<thinking>.*?</thinking>", "", text, flags=re.DOTALL).strip()


def truncate(text: str, max_chars: int = 2000) -> str:
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + f"\n... [{len(text) - max_chars} chars truncated]"


def safe_json_dumps(obj: Any, indent: int = 2) -> str:
    try:
        return json.dumps(obj, indent=indent, default=str)
    except Exception:
        return str(obj)
