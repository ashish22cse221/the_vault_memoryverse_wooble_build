"""
MemoryVerse AI - SQLite Database Layer
Handles all CRUD operations for documents and graph edges.
"""

from __future__ import annotations

import json
import logging
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Generator

from backend.models import SQLITE_SCHEMA

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration — can be overridden by setting the env variable
# ---------------------------------------------------------------------------
DEFAULT_DB_PATH = str(
    Path(__file__).resolve().parents[2] / "data" / "memoryverse.db"
)
DB_PATH: str = os.environ.get("MEMORYVERSE_DB_PATH", DEFAULT_DB_PATH)


# ---------------------------------------------------------------------------
# Connection management
# ---------------------------------------------------------------------------
@contextmanager
def get_connection(db_path: str = DB_PATH) -> Generator[sqlite3.Connection, None, None]:
    """Yield a SQLite connection with row_factory set to sqlite3.Row."""
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Schema initialisation
# ---------------------------------------------------------------------------
def init_db(db_path: str = DB_PATH) -> None:
    """Create the SQLite database and all tables if they do not exist.

    This is idempotent — safe to call on every application start.

    Args:
        db_path: Path to the SQLite database file.
    """
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    with get_connection(db_path) as conn:
        conn.executescript(SQLITE_SCHEMA)

    logger.info("Database initialised at '%s'", db_path)


# ---------------------------------------------------------------------------
# Document CRUD
# ---------------------------------------------------------------------------
def insert_document(doc: dict[str, Any], db_path: str = DB_PATH) -> int:
    """Insert a new document record and return its auto-assigned ID.

    Args:
        doc: Dict with keys matching the documents table columns.
        db_path: Path to the SQLite database file.

    Returns:
        The integer primary key of the newly inserted row.
    """
    sql = """
        INSERT INTO documents
            (title, doc_type, issue_date, organization, raw_text, file_path, extracted_json)
        VALUES
            (:title, :doc_type, :issue_date, :organization, :raw_text, :file_path, :extracted_json)
    """
    with get_connection(db_path) as conn:
        cursor = conn.execute(sql, {
            "title":          doc.get("title", "Untitled"),
            "doc_type":       doc.get("doc_type", "Academic"),
            "issue_date":     doc.get("issue_date") or doc.get("date"),
            "organization":   doc.get("organization"),
            "raw_text":       doc.get("raw_text", ""),
            "file_path":      doc.get("file_path"),
            "extracted_json": (
                json.dumps(doc["extracted_json"])
                if isinstance(doc.get("extracted_json"), dict)
                else doc.get("extracted_json")
            ),
        })
        new_id = cursor.lastrowid

    logger.info("Inserted document id=%d title='%s'", new_id, doc.get("title"))
    return new_id


def get_document(doc_id: int, db_path: str = DB_PATH) -> dict[str, Any] | None:
    """Retrieve a single document by primary key.

    Args:
        doc_id: Primary key of the document.
        db_path: Path to the SQLite database file.

    Returns:
        A dict of column → value, or None if not found.
    """
    sql = "SELECT * FROM documents WHERE id = ?"
    with get_connection(db_path) as conn:
        row = conn.execute(sql, (doc_id,)).fetchone()

    if row is None:
        return None

    result = dict(row)
    if result.get("extracted_json"):
        try:
            result["extracted_json"] = json.loads(result["extracted_json"])
        except json.JSONDecodeError:
            pass

    return result


def get_all_documents(db_path: str = DB_PATH) -> list[dict[str, Any]]:
    """Retrieve all document records ordered by creation time (newest first).

    Args:
        db_path: Path to the SQLite database file.

    Returns:
        List of document dicts.
    """
    sql = "SELECT * FROM documents ORDER BY created_at DESC"
    with get_connection(db_path) as conn:
        rows = conn.execute(sql).fetchall()

    results = []
    for row in rows:
        item = dict(row)
        if item.get("extracted_json"):
            try:
                item["extracted_json"] = json.loads(item["extracted_json"])
            except json.JSONDecodeError:
                pass
        results.append(item)

    return results


def update_document(doc_id: int, data: dict[str, Any], db_path: str = DB_PATH) -> bool:
    """Update specific fields of an existing document.

    Args:
        doc_id: Primary key of the document to update.
        data: Dict of column → new value (only provided columns are updated).
        db_path: Path to the SQLite database file.

    Returns:
        True if a row was updated, False if doc_id was not found.
    """
    if not data:
        return False

    allowed_cols = {"title", "doc_type", "issue_date", "organization", "raw_text", "file_path", "extracted_json"}
    filtered = {k: v for k, v in data.items() if k in allowed_cols}

    if not filtered:
        return False

    # Serialize extracted_json if needed
    if "extracted_json" in filtered and isinstance(filtered["extracted_json"], dict):
        filtered["extracted_json"] = json.dumps(filtered["extracted_json"])

    set_clause = ", ".join(f"{col} = :{col}" for col in filtered)
    filtered["_id"] = doc_id
    sql = f"UPDATE documents SET {set_clause} WHERE id = :_id"  # noqa: S608

    with get_connection(db_path) as conn:
        cursor = conn.execute(sql, filtered)
        updated = cursor.rowcount > 0

    if updated:
        logger.info("Updated document id=%d fields=%s", doc_id, list(filtered.keys()))
    else:
        logger.warning("No document found with id=%d", doc_id)

    return updated


def delete_document(doc_id: int, db_path: str = DB_PATH) -> bool:
    """Delete a document and its associated graph edges.

    Args:
        doc_id: Primary key of the document.
        db_path: Path to the SQLite database file.

    Returns:
        True if the document was deleted, False if not found.
    """
    with get_connection(db_path) as conn:
        conn.execute(
            "DELETE FROM graph_edges WHERE source_id = ? OR target_id = ?",
            (doc_id, doc_id),
        )
        cursor = conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        deleted = cursor.rowcount > 0

    if deleted:
        logger.info("Deleted document id=%d and its edges", doc_id)
    return deleted


def search_documents(query: str, db_path: str = DB_PATH) -> list[dict[str, Any]]:
    """Full-text search across title, organization, and raw_text fields.

    Uses SQLite LIKE for simple substring matching.
    For semantic search, use vector_store.semantic_search instead.

    Args:
        query: Search string (case-insensitive).
        db_path: Path to the SQLite database file.

    Returns:
        List of matching document dicts.
    """
    like_query = f"%{query}%"
    sql = """
        SELECT * FROM documents
        WHERE  title        LIKE :q COLLATE NOCASE
            OR organization LIKE :q COLLATE NOCASE
            OR raw_text     LIKE :q COLLATE NOCASE
            OR doc_type     LIKE :q COLLATE NOCASE
        ORDER BY created_at DESC
    """
    with get_connection(db_path) as conn:
        rows = conn.execute(sql, {"q": like_query}).fetchall()

    results = []
    for row in rows:
        item = dict(row)
        if item.get("extracted_json"):
            try:
                item["extracted_json"] = json.loads(item["extracted_json"])
            except json.JSONDecodeError:
                pass
        results.append(item)

    logger.info("Search '%s' returned %d results", query, len(results))
    return results


# ---------------------------------------------------------------------------
# Graph edge CRUD
# ---------------------------------------------------------------------------
def insert_edge(
    source_id: int,
    target_id: int,
    relation_type: str,
    confidence: float,
    reasoning: str = "",
    db_path: str = DB_PATH,
) -> int:
    """Insert a directed graph edge between two documents.

    Args:
        source_id: ID of the source document.
        target_id: ID of the target document.
        relation_type: Label describing the relationship.
        confidence: Float from 0.0 to 1.0.
        reasoning: LLM-provided explanation.
        db_path: Path to the SQLite database file.

    Returns:
        Primary key of the new edge.
    """
    sql = """
        INSERT INTO graph_edges (source_id, target_id, relation_type, confidence, reasoning)
        VALUES (?, ?, ?, ?, ?)
    """
    with get_connection(db_path) as conn:
        cursor = conn.execute(sql, (source_id, target_id, relation_type, confidence, reasoning))
        edge_id = cursor.lastrowid

    logger.info(
        "Inserted edge id=%d: %d -[%s]-> %d (conf=%.2f)",
        edge_id, source_id, relation_type, target_id, confidence,
    )
    return edge_id


def get_edges_for_document(doc_id: int, db_path: str = DB_PATH) -> list[dict[str, Any]]:
    """Get all edges where the document is either source or target.

    Args:
        doc_id: Document primary key.
        db_path: Path to the SQLite database file.

    Returns:
        List of edge dicts.
    """
    sql = """
        SELECT * FROM graph_edges
        WHERE source_id = ? OR target_id = ?
        ORDER BY confidence DESC
    """
    with get_connection(db_path) as conn:
        rows = conn.execute(sql, (doc_id, doc_id)).fetchall()

    return [dict(row) for row in rows]


def get_all_edges(db_path: str = DB_PATH) -> list[dict[str, Any]]:
    """Retrieve all graph edges.

    Args:
        db_path: Path to the SQLite database file.

    Returns:
        List of edge dicts.
    """
    sql = "SELECT * FROM graph_edges ORDER BY confidence DESC"
    with get_connection(db_path) as conn:
        rows = conn.execute(sql).fetchall()

    return [dict(row) for row in rows]


def get_documents_for_timeline(db_path: str = DB_PATH) -> list[dict[str, Any]]:
    """Return all documents that have a non-null issue_date, sorted chronologically.

    Args:
        db_path: Path to the SQLite database file.

    Returns:
        List of document dicts sorted by issue_date ASC.
    """
    sql = """
        SELECT id, title, doc_type, issue_date, organization, created_at
        FROM documents
        WHERE issue_date IS NOT NULL AND issue_date != ''
        ORDER BY issue_date ASC
    """
    with get_connection(db_path) as conn:
        rows = conn.execute(sql).fetchall()

    return [dict(row) for row in rows]
