"""
FAISS-based vector store client (replaces ChromaDB for Windows compatibility).
"""
import json
import logging
import os
import pickle
from pathlib import Path

logger = logging.getLogger(__name__)

STORE_DIR = Path(os.getenv("CHROMA_PERSIST_PATH", "./faiss_db"))


def get_store_path(name: str = "knowledge") -> Path:
    STORE_DIR.mkdir(parents=True, exist_ok=True)
    return STORE_DIR / name
