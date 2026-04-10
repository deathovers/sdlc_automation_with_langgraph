"""Web search tool – uses SerpAPI if configured, otherwise returns a stub."""
from __future__ import annotations

from langchain_core.tools import tool
from config.settings import settings
from utils.logger import get_logger

log = get_logger(__name__)


def _serpapi_search(query: str, num_results: int = 5) -> str:
    try:
        import httpx
        params = {
            "q": query,
            "api_key": settings.serpapi_api_key,
            "num": num_results,
            "engine": "google",
        }
        resp = httpx.get("https://serpapi.com/search", params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        results = data.get("organic_results", [])
        lines = []
        for r in results[:num_results]:
            title = r.get("title", "")
            link = r.get("link", "")
            snippet = r.get("snippet", "")
            lines.append(f"**{title}**\n{link}\n{snippet}")
        return "\n\n".join(lines) if lines else "No results found."
    except Exception as exc:
        return f"Search error: {exc}"


def web_search(query: str, num_results: int = 5) -> str:
    if settings.search_provider == "serpapi" and settings.serpapi_api_key:
        return _serpapi_search(query, num_results)
    # Graceful stub when no search configured
    log.warning("Web search not configured (SEARCH_PROVIDER=none). Returning stub.")
    return (
        f"[SEARCH DISABLED] Query: {query}\n"
        "Configure SEARCH_PROVIDER=serpapi and SERPAPI_API_KEY to enable real web search."
    )


@tool
def web_search_tool(query: str) -> str:
    """Search the web for a given query and return top results.

    Args:
        query: The search query string.
    """
    return web_search(query)
