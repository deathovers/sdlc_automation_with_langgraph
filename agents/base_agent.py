"""Base agent: LLM factory + shared invoke helpers."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from tenacity import retry, stop_after_attempt, wait_exponential

if TYPE_CHECKING:
    from langchain_core.language_models import BaseChatModel

from config.settings import settings
from utils.logger import get_logger

log = get_logger(__name__)


def get_llm(temperature: Optional[float] = None) -> "BaseChatModel":
    """Initialise the configured LLM."""
    temp = temperature if temperature is not None else settings.llm_temperature

    if settings.llm_provider == "anthropic":
        from langchain_anthropic import ChatAnthropic  # type: ignore
        return ChatAnthropic(
            model=settings.anthropic_model,
            temperature=temp,
            max_tokens=settings.max_tokens,
            anthropic_api_key=settings.anthropic_api_key,
        )
    elif settings.llm_provider == "openai":
        from langchain_openai import ChatOpenAI  # type: ignore
        return ChatOpenAI(
            model=settings.openai_model,
            temperature=temp,
            max_tokens=settings.max_tokens,
            openai_api_key=settings.openai_api_key,
        )
    else:
        raise ValueError(f"Unsupported LLM provider: {settings.llm_provider}")


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
def invoke_llm(
    system_prompt: str,
    user_content: str,
    temperature: Optional[float] = None,
    chat_history: Optional[list] = None,
) -> str:
    """Call the LLM with a system prompt and user message, return text response."""
    llm = get_llm(temperature)
    messages: list = [SystemMessage(content=system_prompt)]
    if chat_history:
        messages.extend(chat_history)
    messages.append(HumanMessage(content=user_content))

    try:
        response = llm.invoke(messages)
        content = response.content
        if isinstance(content, list):
            # Handle multi-part content (Anthropic format)
            content = " ".join(
                block.get("text", "") if isinstance(block, dict) else str(block)
                for block in content
            )
        return str(content)
    except Exception as exc:
        log.error("LLM invocation failed: %s", exc)
        raise


def build_context_summary(state: dict) -> str:
    """Build a concise context string for an agent from the project state."""
    parts = [f"Project: {state.get('project_name', 'Unknown')}"]
    parts.append(f"Requirement: {state.get('project_requirement', '')[:500]}")
    parts.append(f"Current stage: {state.get('current_stage', '')}")

    if state.get("prd"):
        parts.append(f"\n--- PRD (excerpt) ---\n{state['prd'][:800]}")
    if state.get("trd"):
        parts.append(f"\n--- TRD (excerpt) ---\n{state['trd'][:800]}")
    if state.get("architecture"):
        arch = state["architecture"]
        if isinstance(arch, dict) and "adr_text" in arch:
            parts.append(f"\n--- Architecture ---\n{arch['adr_text'][:800]}")
    return "\n".join(parts)
