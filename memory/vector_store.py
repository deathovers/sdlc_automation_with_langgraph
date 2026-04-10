"""ChromaDB-backed long-term memory for agent knowledge retrieval."""
from __future__ import annotations

import json
from typing import Optional

from utils.logger import get_logger

log = get_logger(__name__)


class AgentMemoryStore:
    """Simple in-memory vector store with optional ChromaDB backend."""

    def __init__(self, collection_name: str = "agency_memory"):
        self._collection_name = collection_name
        self._client = None
        self._collection = None
        self._fallback: list[dict] = []
        self._init_chroma()

    def _init_chroma(self) -> None:
        try:
            import chromadb  # type: ignore
            self._client = chromadb.Client()
            self._collection = self._client.get_or_create_collection(
                name=self._collection_name
            )
            log.info("ChromaDB memory store initialised.")
        except ImportError:
            log.warning("chromadb not installed – using in-memory fallback store.")

    def add(self, doc_id: str, text: str, metadata: Optional[dict] = None) -> None:
        """Store a document with optional metadata."""
        if self._collection:
            self._collection.upsert(
                ids=[doc_id],
                documents=[text],
                metadatas=[metadata or {}],
            )
        else:
            self._fallback.append({"id": doc_id, "text": text, "metadata": metadata or {}})

    def query(self, query_text: str, n_results: int = 5) -> list[str]:
        """Retrieve the most similar documents to the query."""
        if self._collection:
            try:
                results = self._collection.query(
                    query_texts=[query_text],
                    n_results=n_results,
                )
                return results.get("documents", [[]])[0]
            except Exception as exc:
                log.warning("ChromaDB query failed: %s", exc)
                return []
        # Fallback: simple substring search
        matched = [
            d["text"] for d in self._fallback
            if query_text.lower() in d["text"].lower()
        ]
        return matched[:n_results]

    def clear(self) -> None:
        """Remove all documents from the store."""
        if self._collection:
            self._collection.delete(where={})  # type: ignore
        self._fallback.clear()


# Module-level singleton
memory_store = AgentMemoryStore()
