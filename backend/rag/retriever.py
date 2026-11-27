"""
FAISS + simple JSON keyword retriever.
Falls back gracefully if FAISS index does not exist yet.
"""
import json
import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

_store_path = Path(os.getenv("CHROMA_PERSIST_PATH", "./faiss_db")) / "knowledge_docs.json"


def retrieve_context(query: str, n_results: int = 3) -> str:
    """
    Retrieve relevant context from the knowledge base.
    Uses simple keyword overlap as a fallback if FAISS index not built.
    """
    try:
        if not _store_path.exists():
            return ""

        with open(_store_path, "r", encoding="utf-8") as f:
            docs = json.load(f)

        # Simple keyword matching
        query_words = set(query.lower().split())
        scored = []
        for doc in docs:
            text = doc.get("text", "")
            words = set(text.lower().split())
            score = len(query_words & words)
            scored.append((score, text))

        scored.sort(key=lambda x: x[0], reverse=True)
        top = [text for _, text in scored[:n_results] if _ > 0]
        return "\n\n---\n\n".join(top) if top else ""

    except Exception as e:
        logger.warning(f"RAG retrieval failed (non-critical): {e}")
        return ""
