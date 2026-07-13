"""
Advanced Local RAG + long-term memory per project.

Uses ChromaDB in local persistent mode (no external server) with a
sentence-transformers embedding function that runs fully offline.
Each project gets its own Chroma collection, so memory never leaks
across clients/projects.
"""
from __future__ import annotations

import logging
import uuid
from typing import Any, Optional

import chromadb
from chromadb.utils import embedding_functions

from caterya_enterprise.config import settings

logger = logging.getLogger("caterya.memory")

_EMBED_MODEL_NAME = "all-MiniLM-L6-v2"


class ProjectMemory:
    """Local, persistent, per-project vector memory (RAG) + key-value long-term memory."""

    def __init__(self, project_id: str) -> None:
        self.project_id = project_id
        self._client = chromadb.PersistentClient(path=str(settings.vector_db_path))
        self._embed_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=_EMBED_MODEL_NAME
        )
        self._collection = self._client.get_or_create_collection(
            name=f"project_{project_id}",
            embedding_function=self._embed_fn,
            metadata={"hnsw:space": "cosine"},
        )

    def add(self, text: str, metadata: Optional[dict[str, Any]] = None) -> str:
        doc_id = str(uuid.uuid4())
        self._collection.add(
            ids=[doc_id],
            documents=[text],
            metadatas=[metadata or {}],
        )
        return doc_id

    def add_many(self, texts: list[str], metadatas: Optional[list[dict[str, Any]]] = None) -> list[str]:
        ids = [str(uuid.uuid4()) for _ in texts]
        self._collection.add(ids=ids, documents=texts, metadatas=metadatas or [{} for _ in texts])
        return ids

    def query(self, query_text: str, n_results: int = 5) -> list[dict[str, Any]]:
        if self._collection.count() == 0:
            return []
        n_results = min(n_results, self._collection.count())
        result = self._collection.query(query_texts=[query_text], n_results=n_results)
        hits = []
        for doc, meta, dist in zip(
            result.get("documents", [[]])[0],
            result.get("metadatas", [[]])[0],
            result.get("distances", [[]])[0],
        ):
            hits.append({"text": doc, "metadata": meta, "distance": dist})
        return hits

    def context_block(self, query_text: str, n_results: int = 5, max_chars: int = 3000) -> str:
        """Convenience helper: pre-formatted context string ready to inject into a prompt."""
        hits = self.query(query_text, n_results=n_results)
        if not hits:
            return ""
        block = "\n---\n".join(h["text"] for h in hits)
        return block[:max_chars]

    def wipe(self) -> None:
        """Delete all memory for this project (data-sovereignty: user can always erase)."""
        self._client.delete_collection(name=f"project_{self.project_id}")
        logger.info("Wiped memory for project '%s'", self.project_id)
