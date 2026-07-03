"""
MemoryVerse AI - Vector Store (ChromaDB + sentence-transformers)
Handles embedding generation and semantic similarity search.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DEFAULT_CHROMA_PATH = str(
    Path(__file__).resolve().parents[2] / "data" / "chroma"
)
CHROMA_PATH: str = os.environ.get("MEMORYVERSE_CHROMA_PATH", DEFAULT_CHROMA_PATH)
COLLECTION_NAME = "memoryverse_docs"
DEFAULT_EMBED_MODEL = "all-MiniLM-L6-v2"
EMBED_MODEL: str = os.environ.get("MEMORYVERSE_EMBED_MODEL", DEFAULT_EMBED_MODEL)

# Point HuggingFace cache into the project data folder so it's never lost
_HF_CACHE = str(Path(__file__).resolve().parents[2] / "data" / "hf_cache")
os.environ.setdefault("HF_HOME", _HF_CACHE)
os.environ.setdefault("SENTENCE_TRANSFORMERS_HOME", _HF_CACHE)


# ---------------------------------------------------------------------------
# Module-level singletons (initialized lazily)
# ---------------------------------------------------------------------------
_chroma_client = None
_collection = None
_embed_model = None


def _get_embed_model():
    """Return the sentence-transformers model (lazy-loaded singleton)."""
    global _embed_model
    if _embed_model is None:
        try:
            from sentence_transformers import SentenceTransformer
            logger.info("Loading embedding model '%s' …", EMBED_MODEL)
            _embed_model = SentenceTransformer(EMBED_MODEL)
            logger.info("Embedding model loaded.")
        except ImportError as exc:
            raise RuntimeError(
                "sentence-transformers not installed. Run: pip install sentence-transformers"
            ) from exc
    return _embed_model


def _get_collection():
    """Return the Chroma collection (lazy-loaded singleton)."""
    global _chroma_client, _collection
    if _collection is None:
        try:
            import chromadb
            from chromadb.config import Settings

            Path(CHROMA_PATH).mkdir(parents=True, exist_ok=True)

            _chroma_client = chromadb.PersistentClient(
                path=CHROMA_PATH,
                settings=Settings(anonymized_telemetry=False),
            )
            _collection = _chroma_client.get_or_create_collection(
                name=COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},
            )
            logger.info(
                "Chroma collection '%s' ready at '%s' (%d docs)",
                COLLECTION_NAME,
                CHROMA_PATH,
                _collection.count(),
            )
        except ImportError as exc:
            raise RuntimeError(
                "chromadb not installed. Run: pip install chromadb"
            ) from exc
    return _collection


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def init_vector_store(chroma_path: str = CHROMA_PATH) -> None:
    """Initialise the Chroma persistent client and ensure the collection exists.

    This is idempotent — safe to call on every application start.

    Args:
        chroma_path: Directory where Chroma persists its data.
    """
    global CHROMA_PATH
    CHROMA_PATH = chroma_path
    _get_collection()
    logger.info("Vector store initialised.")


def embed_and_store(
    doc_id: int,
    title: str,
    summary: str,
    skills: list[str],
    metadata: dict[str, Any] | None = None,
) -> None:
    """Embed a document and store it in the Chroma collection.

    The document text used for embedding is:
        "<title>. <summary>. Skills: <comma-separated skills>"

    Args:
        doc_id: Unique integer ID of the document (used as Chroma document ID).
        title: Document title.
        summary: Short summary of the document.
        skills: List of skills mentioned in the document.
        metadata: Additional key-value metadata to store alongside the embedding.
    """
    collection = _get_collection()
    embed_model = _get_embed_model()

    # Build the text to embed
    skills_str = ", ".join(skills) if skills else ""
    embed_text = f"{title}. {summary}"
    if skills_str:
        embed_text += f" Skills: {skills_str}"

    embedding: list[float] = embed_model.encode(embed_text, normalize_embeddings=True).tolist()

    # Build metadata dict (Chroma requires string/int/float/bool values only)
    chroma_metadata: dict[str, Any] = {
        "doc_id": doc_id,
        "title": title,
        "skills": skills_str,
    }
    if metadata:
        for k, v in metadata.items():
            if isinstance(v, (str, int, float, bool)):
                chroma_metadata[k] = v
            else:
                chroma_metadata[k] = str(v)

    chroma_id = str(doc_id)

    # Upsert so re-ingesting the same doc_id updates the embedding
    collection.upsert(
        ids=[chroma_id],
        embeddings=[embedding],
        documents=[embed_text],
        metadatas=[chroma_metadata],
    )
    logger.info("Stored embedding for doc_id=%d (text length=%d)", doc_id, len(embed_text))


def semantic_search(query: str, top_k: int = 5) -> list[dict[str, Any]]:
    """Search the vector store for documents semantically similar to the query.

    Args:
        query: Natural language query string.
        top_k: Maximum number of results to return.

    Returns:
        List of result dicts, each containing:
            - doc_id (int)
            - title (str)
            - distance (float, lower = more similar for cosine space)
            - score (float, 1 - distance, higher = more similar)
            - document (str, the text that was embedded)
            - metadata (dict)
    """
    if not query.strip():
        return []

    collection = _get_collection()
    embed_model = _get_embed_model()

    query_embedding: list[float] = embed_model.encode(query, normalize_embeddings=True).tolist()

    n_results = min(top_k, collection.count())
    if n_results == 0:
        logger.info("Vector store is empty — no results for query '%s'", query)
        return []

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        include=["distances", "documents", "metadatas"],
    )

    output: list[dict[str, Any]] = []
    ids = results.get("ids", [[]])[0]
    distances = results.get("distances", [[]])[0]
    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]

    for chroma_id, dist, doc_text, meta in zip(ids, distances, documents, metadatas):
        output.append({
            "doc_id":   int(chroma_id),
            "title":    meta.get("title", ""),
            "distance": round(float(dist), 4),
            "score":    round(1.0 - float(dist), 4),
            "document": doc_text,
            "metadata": meta,
        })

    logger.info("Semantic search for '%s' returned %d results", query, len(output))
    return output


def delete_embedding(doc_id: int) -> None:
    """Remove the embedding for a document from the vector store.

    Args:
        doc_id: ID of the document whose embedding should be removed.
    """
    collection = _get_collection()
    collection.delete(ids=[str(doc_id)])
    logger.info("Deleted embedding for doc_id=%d", doc_id)


def get_collection_stats() -> dict[str, Any]:
    """Return basic statistics about the vector store collection.

    Returns:
        Dict with 'collection_name', 'document_count', and 'embed_model'.
    """
    collection = _get_collection()
    return {
        "collection_name": COLLECTION_NAME,
        "document_count":  collection.count(),
        "embed_model":     EMBED_MODEL,
        "chroma_path":     CHROMA_PATH,
    }
