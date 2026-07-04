"""
MemoryVerse AI - FastAPI Backend
Exposes all ingestion, retrieval, graph, and RAG endpoints.
"""

from __future__ import annotations

import logging
import os
import re
import shutil
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.responses import FileResponse
from collections import Counter

from backend.graph.knowledge_graph import KnowledgeGraph
from backend.ingestion.extractor import extract_structured_data
from backend.ingestion.parsers import parse_file, scrape_url
from backend.models import IngestResponse, IngestURLRequest, QueryResponse
from backend.query.rag_engine import RAGEngine
from backend.storage.database import (
    delete_document,
    get_all_documents,
    get_document,
    get_documents_for_timeline,
    init_db,
    insert_document,
    search_documents,
)
from backend.storage.vector_store import (
    embed_and_store,
    get_collection_stats,
    init_vector_store,
    semantic_search,
)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logging.getLogger("chromadb.telemetry").setLevel(logging.CRITICAL)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
OLLAMA_MODEL: str = os.environ.get("MEMORYVERSE_MODEL", "qwen2.5:0.5b")
OLLAMA_HOST: str = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
ORIGINALS_DIR: str = str(
    Path(__file__).resolve().parents[1] / "data" / "originals"
)
PYVIS_OUTPUT: str = str(
    Path(__file__).resolve().parents[1] / "data" / "graph.html"
)

# ---------------------------------------------------------------------------
# Shared state  (populated during lifespan startup)
# ---------------------------------------------------------------------------
knowledge_graph = KnowledgeGraph()
rag_engine: RAGEngine | None = None

def _reindex_existing_records() -> None:
    """Keep the vector index aligned with SQLite across embedding upgrades."""
    for doc in get_all_documents():
        data = doc.get("extracted_json") or {}
        embed_and_store(
            doc_id=doc["id"],
            title=doc.get("title", "Untitled"),
            summary=data.get("summary", "") if isinstance(data, dict) else "",
            skills=data.get("skills", []) if isinstance(data, dict) else [],
            metadata={
                "doc_type": doc.get("doc_type", ""),
                "organization": doc.get("organization") or "",
                "date": doc.get("issue_date") or "",
            },
        )


# ---------------------------------------------------------------------------
# Lifespan  (replaces deprecated @app.on_event)
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialise DB, vector store, graph, and RAG engine on startup."""
    global rag_engine

    logger.info("MemoryVerse AI starting up …")
    Path(ORIGINALS_DIR).mkdir(parents=True, exist_ok=True)

    try:
        init_db()
    except Exception as exc:
        logger.error("DB init failed: %s", exc)

    try:
        init_vector_store()
    except Exception as exc:
        logger.error("Vector store init failed: %s", exc)

    try:
        knowledge_graph.load_from_db()
    except Exception as exc:
        logger.error("Graph load failed: %s", exc)

    try:
        rag_engine = RAGEngine(
            knowledge_graph=knowledge_graph,
            model=OLLAMA_MODEL,
            ollama_host=OLLAMA_HOST,
        )
    except Exception as exc:
        logger.error("RAG engine init failed: %s", exc)

    try:
        _reindex_existing_records()
    except Exception as exc:
        logger.warning("Vector reindex skipped: %s", exc)

    stats = knowledge_graph.stats()
    logger.info(
        "Startup complete — graph: %d nodes, %d edges",
        stats["node_count"],
        stats["edge_count"],
    )

    yield  # ← app is live here

    logger.info("MemoryVerse AI shutting down.")


# ---------------------------------------------------------------------------
# FastAPI application
# ---------------------------------------------------------------------------
app = FastAPI(
    title="MemoryVerse AI",
    description="AI-powered Digital Identity System",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Internal helper: full ingestion pipeline
# ---------------------------------------------------------------------------
def _run_ingestion_pipeline(
    raw_text: str,
    file_path: str | None = None,
) -> tuple[int, Any]:
    """Extract, persist to SQLite + Chroma + graph, return (doc_id, ExtractedDoc)."""

    # 1 — LLM extraction
    extracted = extract_structured_data(
        raw_text, model=OLLAMA_MODEL, ollama_host=OLLAMA_HOST
    )

    # 2 — SQLite
    doc_record = {
        "title":          extracted.title,
        "doc_type":       extracted.doc_type,
        "issue_date":     extracted.date,
        "organization":   extracted.organization,
        "raw_text":       raw_text,
        "file_path":      file_path,
        "extracted_json": extracted.model_dump(),
    }
    doc_id = insert_document(doc_record)

    # 3 — Knowledge graph node
    knowledge_graph.add_node(
        doc_id=doc_id,
        doc_type=extracted.doc_type,
        label=extracted.title,
        date=extracted.date,
        organization=extracted.organization,
        summary=extracted.summary,
    )

    # 4 — Vector embedding
    embed_and_store(
        doc_id=doc_id,
        title=extracted.title,
        summary=extracted.summary,
        skills=extracted.skills,
        metadata={
            "doc_type":     extracted.doc_type,
            "organization": extracted.organization or "",
            "date":         extracted.date or "",
        },
    )

    # 5 — Relationship inference
    knowledge_graph.infer_and_add_edges(
        new_doc_id=doc_id,
        new_doc_summary=extracted.summary,
        model=OLLAMA_MODEL,
        ollama_host=OLLAMA_HOST,
    )

    return doc_id, extracted


# ===========================================================================
# Endpoints
# ===========================================================================

# ── Health ──────────────────────────────────────────────────────────────────

@app.get("/", tags=["Health"])
def root() -> dict[str, str]:
    return {"status": "ok", "service": "MemoryVerse AI"}


@app.get("/health", tags=["Health"])
def health() -> dict[str, Any]:
    """Detailed health check — graph and vector store stats."""
    graph_stats = knowledge_graph.stats()
    try:
        vs_stats = get_collection_stats()
    except Exception as exc:
        vs_stats = {"error": str(exc)}
    return {"status": "ok", "graph": graph_stats, "vector_store": vs_stats}


# ── Ingestion ────────────────────────────────────────────────────────────────

@app.post("/ingest", response_model=IngestResponse, tags=["Ingestion"])
async def ingest_file(file: UploadFile = File(...)) -> IngestResponse:
    """Upload a file (PDF / DOCX / image) and run the full ingestion pipeline."""
    orig_dir = Path(ORIGINALS_DIR)
    orig_dir.mkdir(parents=True, exist_ok=True)

    safe_name = Path(file.filename).name
    dest_path = orig_dir / safe_name

    # Avoid overwriting existing files
    counter = 1
    while dest_path.exists():
        stem, suffix = Path(safe_name).stem, Path(safe_name).suffix
        dest_path = orig_dir / f"{stem}_{counter}{suffix}"
        counter += 1

    try:
        with dest_path.open("wb") as fh:
            shutil.copyfileobj(file.file, fh)
    finally:
        await file.close()

    logger.info("Saved upload → '%s'", dest_path)

    try:
        raw_text = parse_file(str(dest_path))
    except (ValueError, RuntimeError, FileNotFoundError) as exc:
        dest_path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not raw_text.strip():
        dest_path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail="No text extracted from file.")

    try:
        doc_id, extracted = _run_ingestion_pipeline(raw_text, file_path=str(dest_path))
    except Exception as exc:
        logger.error("Ingestion pipeline error: %s", exc)
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {exc}") from exc

    return IngestResponse(
        doc_id=doc_id,
        message=f"'{extracted.title}' ingested successfully.",
        extracted=extracted,
    )


@app.post("/ingest/batch", tags=["Ingestion"])
async def ingest_batch(files: list[UploadFile] = File(...)) -> dict[str, Any]:
    """Ingest multiple originals in one request and index them as one journey."""
    if not files:
        raise HTTPException(status_code=422, detail="Select at least one file.")
    if len(files) > 25:
        raise HTTPException(status_code=422, detail="A batch can contain at most 25 files.")

    results: list[dict[str, Any]] = []
    failures: list[dict[str, str]] = []
    for file in files:
        try:
            response = await ingest_file(file)
            results.append(response.model_dump())
        except HTTPException as exc:
            failures.append({"filename": file.filename or "unknown", "error": str(exc.detail)})

    if not results:
        raise HTTPException(status_code=422, detail={"message": "No files could be ingested.", "failures": failures})

    return {
        "message": f"Understood {len(results)} file{'s' if len(results) != 1 else ''}.",
        "processed": len(results),
        "failed": len(failures),
        "documents": results,
        "failures": failures,
    }


@app.post("/ingest/url", response_model=IngestResponse, tags=["Ingestion"])
def ingest_url(request: IngestURLRequest) -> IngestResponse:
    """Scrape a public URL and ingest its content."""
    try:
        raw_text = scrape_url(request.url)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not raw_text.strip():
        raise HTTPException(status_code=422, detail="No text scraped from URL.")

    try:
        doc_id, extracted = _run_ingestion_pipeline(raw_text, file_path=request.url)
    except Exception as exc:
        logger.error("URL ingestion error: %s", exc)
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {exc}") from exc

    return IngestResponse(
        doc_id=doc_id,
        message=f"URL '{extracted.title}' ingested successfully.",
        extracted=extracted,
    )


# ── Documents ────────────────────────────────────────────────────────────────

@app.get("/documents", tags=["Documents"])
def list_documents() -> list[dict[str, Any]]:
    return get_all_documents()


@app.get("/documents/{doc_id}", tags=["Documents"])
def get_single_document(doc_id: int) -> dict[str, Any]:
    doc = get_document(doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail=f"Document {doc_id} not found.")
    return doc


@app.get("/documents/{doc_id}/download", tags=["Documents"])
def download_document(doc_id: int):
    doc = get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    file_path = doc.get("file_path")
    if not file_path or str(file_path).startswith(("http://", "https://")):
        raise HTTPException(status_code=404, detail="This record does not have a local original.")
    path = Path(file_path).resolve()
    originals = Path(ORIGINALS_DIR).resolve()
    if originals not in path.parents or not path.is_file():
        raise HTTPException(status_code=404, detail="Original file is unavailable.")
    return FileResponse(path, filename=path.name)


@app.delete("/documents/{doc_id}", tags=["Documents"])
def remove_document(doc_id: int) -> dict[str, str]:
    from backend.storage.vector_store import delete_embedding

    if get_document(doc_id) is None:
        raise HTTPException(status_code=404, detail=f"Document {doc_id} not found.")

    delete_document(doc_id)
    try:
        delete_embedding(doc_id)
    except Exception as exc:
        logger.warning("Could not delete embedding for doc %d: %s", doc_id, exc)

    knowledge_graph.remove_node(doc_id)
    return {"message": f"Document {doc_id} deleted."}


@app.get("/documents/search/{query}", tags=["Documents"])
def search(query: str) -> list[dict[str, Any]]:
    return search_documents(query)


# ── Graph ────────────────────────────────────────────────────────────────────

@app.get("/graph", tags=["Graph"])
def get_graph() -> dict[str, Any]:
    return knowledge_graph.get_graph_data()


@app.get("/graph/export", response_class=HTMLResponse, tags=["Graph"])
def export_graph() -> HTMLResponse:
    try:
        knowledge_graph.export_pyvis(output_path=PYVIS_OUTPUT)
        html_content = Path(PYVIS_OUTPUT).read_text(encoding="utf-8")
        return HTMLResponse(content=html_content)
    except Exception as exc:
        logger.error("Graph export failed: %s", exc)
        raise HTTPException(status_code=500, detail=f"Graph export failed: {exc}") from exc


# ── RAG Query ────────────────────────────────────────────────────────────────

@app.post("/query", response_model=QueryResponse, tags=["Query"])
def query(question: str = Form(...)) -> QueryResponse:
    if not question.strip():
        raise HTTPException(status_code=422, detail="Question cannot be empty.")
    if rag_engine is None:
        raise HTTPException(status_code=503, detail="RAG engine not ready.")
    return rag_engine.answer_query(question)


@app.post("/query/json", response_model=QueryResponse, tags=["Query"])
def query_json(body: dict[str, str]) -> QueryResponse:
    question = body.get("question", "").strip()
    if not question:
        raise HTTPException(status_code=422, detail="'question' field required.")
    if rag_engine is None:
        raise HTTPException(status_code=503, detail="RAG engine not ready.")
    return rag_engine.answer_query(question)


# ── Timeline ─────────────────────────────────────────────────────────────────

@app.get("/timeline", tags=["Timeline"])
def get_timeline() -> list[dict[str, Any]]:
    items = get_documents_for_timeline()

    def timeline_key(item: dict[str, Any]) -> tuple[int, str]:
        date = item.get("issue_date") or ""
        match = re.search(r"(?:19|20)\d{2}", date)
        return (int(match.group()) if match else 0, date)

    return sorted(items, key=timeline_key)


# ── Semantic search ───────────────────────────────────────────────────────────

@app.get("/search/semantic", tags=["Search"])
def semantic_search_endpoint(q: str, top_k: int = 5) -> list[dict[str, Any]]:
    if not q.strip():
        raise HTTPException(status_code=422, detail="Query 'q' cannot be empty.")
    return semantic_search(q, top_k=min(top_k, 20))


@app.get("/profile", tags=["Insights"])
def profile() -> dict[str, Any]:
    documents = get_all_documents()
    type_counts = Counter(doc.get("doc_type", "Other") for doc in documents)
    skill_counts: Counter[str] = Counter()
    organizations: Counter[str] = Counter()
    for doc in documents:
        data = doc.get("extracted_json") or {}
        if isinstance(data, dict):
            skill_counts.update(data.get("skills", []))
        if doc.get("organization"):
            organizations[doc["organization"]] += 1
    years = [
        int(match.group()) for doc in documents
        if (match := re.search(r"(?:19|20)\d{2}", doc.get("issue_date") or ""))
    ]
    return {
        "identity_strength": min(100, 35 + len(documents) * 5 + len(skill_counts) * 2 + knowledge_graph.stats()["edge_count"]),
        "documents": len(documents),
        "relationships": knowledge_graph.stats()["edge_count"],
        "skills": [{"name": name, "evidence": count} for name, count in skill_counts.most_common(12)],
        "categories": dict(type_counts),
        "organizations": [{"name": name, "records": count} for name, count in organizations.most_common(5)],
        "journey_span": f"{min(years)}–{max(years)}" if years else "Building",
    }
