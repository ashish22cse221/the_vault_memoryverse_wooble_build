"""Local semantic vector store using Chroma and dependency-free feature hashing."""

from __future__ import annotations

import hashlib
import logging
import math
import os
import re
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)
CHROMA_PATH = os.environ.get(
    "MEMORYVERSE_CHROMA_PATH",
    str(Path(__file__).resolve().parents[2] / "data" / "chroma"),
)
COLLECTION_NAME = "memoryverse_docs_v3"
EMBED_MODEL = "MemoryHash-384 (local semantic hashing)"
_client = None
_collection = None


def _features(text: str) -> list[float]:
    """Create a normalized 384-dim semantic vector without a model download."""
    dim = 384
    vector = [0.0] * dim
    words = re.findall(r"[a-z0-9+#.-]{2,}", text.lower())
    terms = words + [f"{a}_{b}" for a, b in zip(words, words[1:])]
    for term in terms:
        digest = hashlib.blake2b(term.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "little") % dim
        vector[idx] += 1.0 + math.log1p(len(term))
    norm = math.sqrt(sum(x * x for x in vector)) or 1.0
    return [x / norm for x in vector]


def _get_collection():
    global _client, _collection
    if _collection is None:
        import chromadb
        from chromadb.config import Settings
        Path(CHROMA_PATH).mkdir(parents=True, exist_ok=True)
        _client = chromadb.PersistentClient(
            path=CHROMA_PATH, settings=Settings(anonymized_telemetry=False)
        )
        _collection = _client.get_or_create_collection(
            COLLECTION_NAME, metadata={"hnsw:space": "cosine"}
        )
    return _collection


def init_vector_store(chroma_path: str = CHROMA_PATH) -> None:
    global CHROMA_PATH
    CHROMA_PATH = chroma_path
    _get_collection()


def embed_and_store(
    doc_id: int, title: str, summary: str, skills: list[str],
    metadata: dict[str, Any] | None = None,
) -> None:
    text = f"{title}. {summary}. Skills: {', '.join(skills)}"
    meta: dict[str, Any] = {"doc_id": doc_id, "title": title, "skills": ", ".join(skills)}
    meta.update({k: v if isinstance(v, (str, int, float, bool)) else str(v) for k, v in (metadata or {}).items()})
    _get_collection().upsert(
        ids=[str(doc_id)], embeddings=[_features(text)], documents=[text], metadatas=[meta]
    )


def semantic_search(query: str, top_k: int = 5) -> list[dict[str, Any]]:
    collection = _get_collection()
    count = collection.count()
    if not query.strip() or count == 0:
        return []
    result = collection.query(
        query_embeddings=[_features(query)], n_results=min(top_k, count),
        include=["distances", "documents", "metadatas"],
    )
    output = []
    for cid, distance, document, meta in zip(
        result["ids"][0], result["distances"][0], result["documents"][0], result["metadatas"][0]
    ):
        output.append({
            "doc_id": int(cid), "title": meta.get("title", ""),
            "distance": round(float(distance), 4),
            "score": round(max(0.0, 1.0 - float(distance)), 4),
            "document": document, "metadata": meta,
        })
    return output


def delete_embedding(doc_id: int) -> None:
    _get_collection().delete(ids=[str(doc_id)])


def get_collection_stats() -> dict[str, Any]:
    return {
        "collection_name": COLLECTION_NAME,
        "document_count": _get_collection().count(),
        "embed_model": EMBED_MODEL,
        "chroma_path": CHROMA_PATH,
    }
