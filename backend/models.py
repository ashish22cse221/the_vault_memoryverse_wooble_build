"""
MemoryVerse AI - Data Models
Pydantic schemas and SQLite table definitions.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Document type enum (as a Literal for Pydantic)
# ---------------------------------------------------------------------------
DocType = Literal[
    "Project",
    "Skill",
    "Certification",
    "Internship",
    "Achievement",
    "Academic",
]


# ---------------------------------------------------------------------------
# Core extraction schema — returned by the LLM extractor
# ---------------------------------------------------------------------------
class ExtractedDoc(BaseModel):
    """Structured metadata extracted from a raw document by the LLM."""

    doc_type: DocType = Field(
        ..., description="Category of the document"
    )
    title: str = Field(..., description="Human-readable title of the document")
    date: Optional[str] = Field(
        None, description="Issue / completion date (ISO-8601 preferred)"
    )
    organization: Optional[str] = Field(
        None, description="Issuing or related organization / institution"
    )
    skills: list[str] = Field(
        default_factory=list,
        description="Skills mentioned or demonstrated in the document",
    )
    related_entities: list[str] = Field(
        default_factory=list,
        description="People, projects, or other named entities referenced",
    )
    summary: str = Field(
        ..., description="A concise 2-3 sentence summary of the document"
    )


# ---------------------------------------------------------------------------
# Graph edge schema
# ---------------------------------------------------------------------------
class GraphEdge(BaseModel):
    """A directed relationship between two documents in the knowledge graph."""

    source_id: int = Field(..., description="ID of the source document")
    target_id: int = Field(..., description="ID of the target document")
    relation_type: str = Field(
        ..., description="Label describing the relationship (e.g. 'uses_skill')"
    )
    confidence: float = Field(
        ..., ge=0.0, le=1.0, description="Confidence score from 0 to 1"
    )
    reasoning: str = Field(
        ..., description="LLM reasoning for why this edge was inferred"
    )


# ---------------------------------------------------------------------------
# Full document record (as stored in SQLite)
# ---------------------------------------------------------------------------
class DocumentRecord(BaseModel):
    """Complete document record as stored in the database."""

    id: Optional[int] = Field(None, description="Auto-assigned primary key")
    title: str
    doc_type: DocType
    issue_date: Optional[str] = None
    organization: Optional[str] = None
    raw_text: str = Field(default="", description="Full extracted text")
    file_path: Optional[str] = Field(
        None, description="Path to the original file on disk"
    )
    extracted_json: Optional[str] = Field(
        None, description="JSON-serialized ExtractedDoc"
    )
    created_at: Optional[str] = Field(
        default_factory=lambda: datetime.utcnow().isoformat(),
        description="UTC timestamp of ingestion",
    )

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Query / RAG response schema
# ---------------------------------------------------------------------------
class SourceCitation(BaseModel):
    """A single document cited in a RAG answer."""

    doc_id: int
    title: str
    doc_type: DocType
    relevance_score: float = Field(ge=0.0, le=1.0)
    excerpt: Optional[str] = None


class QueryResponse(BaseModel):
    """Response returned by the RAG engine for a user question."""

    question: str
    answer: str
    sources: list[SourceCitation] = Field(default_factory=list)
    graph_neighbors_used: list[int] = Field(
        default_factory=list,
        description="IDs of graph-neighbor documents included in context",
    )


# ---------------------------------------------------------------------------
# Ingest request / response helpers
# ---------------------------------------------------------------------------
class IngestURLRequest(BaseModel):
    url: str = Field(..., description="Public URL to scrape and ingest")


class IngestResponse(BaseModel):
    doc_id: int
    message: str
    extracted: ExtractedDoc


# ---------------------------------------------------------------------------
# SQLite DDL (used by database.py)
# ---------------------------------------------------------------------------
SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    title        TEXT    NOT NULL,
    doc_type     TEXT    NOT NULL,
    issue_date   TEXT,
    organization TEXT,
    raw_text     TEXT    DEFAULT '',
    file_path    TEXT,
    extracted_json TEXT,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS graph_edges (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id     INTEGER NOT NULL REFERENCES documents(id),
    target_id     INTEGER NOT NULL REFERENCES documents(id),
    relation_type TEXT    NOT NULL,
    confidence    REAL    NOT NULL DEFAULT 0.0,
    reasoning     TEXT    DEFAULT '',
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_documents_doc_type  ON documents(doc_type);
CREATE INDEX IF NOT EXISTS idx_documents_issue_date ON documents(issue_date);
CREATE INDEX IF NOT EXISTS idx_graph_edges_source   ON graph_edges(source_id);
CREATE INDEX IF NOT EXISTS idx_graph_edges_target   ON graph_edges(target_id);
"""
