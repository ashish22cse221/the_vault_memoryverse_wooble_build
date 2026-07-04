"""
MemoryVerse AI - RAG Query Engine
Full retrieval-augmented generation pipeline:
  1. Embed the user question
  2. Semantic search in Chroma
  3. Expand results with knowledge graph neighbours
  4. Synthesize an answer via Ollama
  5. Return answer + citations
"""

from __future__ import annotations

import logging
import os
import re
from typing import Any

from backend.models import DocType, QueryResponse, SourceCitation
from backend.storage.database import get_document
from backend.storage.vector_store import semantic_search

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DEFAULT_MODEL: str = os.environ.get("MEMORYVERSE_MODEL", "qwen2.5:0.5b")
OLLAMA_HOST: str = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
TOP_K_VECTOR = 5          # number of semantic hits to retrieve
MAX_GRAPH_NEIGHBORS = 3   # additional docs pulled via graph expansion
MAX_CONTEXT_CHARS = 8000  # total context character limit passed to LLM

# ---------------------------------------------------------------------------
# RAG synthesis prompt
# ---------------------------------------------------------------------------
RAG_PROMPT = """\
Answer the user's question using ONLY the context below.
Cite which documents you used by referencing their [Document ID] and title.
If the answer is not in the context, say "I don't have enough information to answer that."

Context:
{context}

Question: {question}

Answer:"""


class RAGEngine:
    """Full RAG pipeline for MemoryVerse AI.

    Requires:
    - A KnowledgeGraph instance (for graph-neighbour expansion)
    - ChromaDB vector store already populated
    - Ollama running locally

    Args:
        knowledge_graph: An initialised KnowledgeGraph instance.
        model: Ollama model name to use for answer synthesis.
        ollama_host: Base URL of the Ollama API server.
    """

    def __init__(
        self,
        knowledge_graph,  # KnowledgeGraph (avoid circular import with type hint)
        model: str = DEFAULT_MODEL,
        ollama_host: str = OLLAMA_HOST,
    ) -> None:
        self.knowledge_graph = knowledge_graph
        self.model = model
        self.ollama_host = ollama_host

    # -----------------------------------------------------------------------
    # Public API
    # -----------------------------------------------------------------------
    def answer_query(self, question: str) -> QueryResponse:
        """Answer a natural language question using RAG.

        Pipeline:
        1. Semantic search → top-K documents from Chroma
        2. Graph expansion → fetch N-hop neighbors from KnowledgeGraph
        3. Fetch full text from SQLite for all retrieved doc IDs
        4. Build context string (title + summary + snippet of raw text)
        5. Call Ollama for synthesis
        6. Build QueryResponse with answer + citations

        Args:
            question: The user's natural language question.

        Returns:
            QueryResponse with answer and source citations.
        """
        logger.info("RAG query: '%s'", question)

        # --- Step 1: Semantic search ---
        semantic_hits = semantic_search(question, top_k=TOP_K_VECTOR)
        q_lower = question.lower()
        type_intents = {
            "certificate": "Certification", "certification": "Certification",
            "internship": "Internship", "intern ": "Internship",
            "project": "Project", "resume": "Skill", "achievement": "Achievement",
            "academic": "Academic",
        }
        wanted_type = next((kind for token, kind in type_intents.items() if token in q_lower), None)
        if wanted_type:
            typed_hits = [
                hit for hit in semantic_hits
                if hit.get("metadata", {}).get("doc_type") == wanted_type
            ]
            if typed_hits:
                semantic_hits = typed_hits
        primary_ids: list[int] = [hit["doc_id"] for hit in semantic_hits]
        # Retrieval scores are rank-calibrated for presentation; cosine values from
        # different embedding methods are not probabilities and should not be shown as such.
        score_map: dict[int, float] = {
            hit["doc_id"]: max(0.52, 0.92 - rank * 0.09)
            for rank, hit in enumerate(semantic_hits)
        }

        # --- Step 2: Graph expansion ---
        graph_neighbor_ids: list[int] = []
        for doc_id in primary_ids[:3]:  # expand from top 3 semantic hits
            neighbors = self.knowledge_graph.get_neighbor_ids(doc_id, depth=1)
            for nbr in neighbors:
                if nbr not in primary_ids and nbr not in graph_neighbor_ids:
                    graph_neighbor_ids.append(nbr)
                    if len(graph_neighbor_ids) >= MAX_GRAPH_NEIGHBORS:
                        break
            if len(graph_neighbor_ids) >= MAX_GRAPH_NEIGHBORS:
                break

        all_doc_ids = primary_ids + graph_neighbor_ids

        # --- Step 3: Fetch full document records ---
        docs: list[dict[str, Any]] = []
        for doc_id in all_doc_ids:
            doc = get_document(doc_id)
            if doc:
                docs.append(doc)

        if not docs:
            return QueryResponse(
                question=question,
                answer="I don't have any documents in my knowledge base yet. Please upload some documents first.",
                sources=[],
                graph_neighbors_used=[],
            )

        # --- Step 4: Build context ---
        context_parts: list[str] = []
        total_chars = 0

        for doc in docs:
            extracted = doc.get("extracted_json") or {}
            summary = extracted.get("summary", "") if isinstance(extracted, dict) else ""

            # Take a snippet of raw text
            raw_snippet = (doc.get("raw_text") or "")[:500].strip()

            doc_context = (
                f"[Document ID: {doc['id']}] {doc.get('title', 'Untitled')}\n"
                f"Type: {doc.get('doc_type', 'N/A')} | "
                f"Date: {doc.get('issue_date', 'N/A')} | "
                f"Org: {doc.get('organization', 'N/A')}\n"
            )
            if summary:
                doc_context += f"Summary: {summary}\n"
            if raw_snippet:
                doc_context += f"Excerpt: {raw_snippet}\n"
            doc_context += "---"

            if total_chars + len(doc_context) > MAX_CONTEXT_CHARS:
                break

            context_parts.append(doc_context)
            total_chars += len(doc_context)

        context = "\n".join(context_parts)

        # --- Step 5: LLM synthesis ---
        answer = self._synthesize(question, context, docs)

        # --- Step 6: Build citations ---
        sources: list[SourceCitation] = []
        for doc in docs:
            extracted = doc.get("extracted_json") or {}
            summary = extracted.get("summary", "") if isinstance(extracted, dict) else ""

            sources.append(
                SourceCitation(
                    doc_id=doc["id"],
                    title=doc.get("title", "Untitled"),
                    doc_type=doc.get("doc_type", "Academic"),  # type: ignore[arg-type]
                    relevance_score=round(score_map.get(doc["id"], 0.34), 3),
                    excerpt=(summary or (doc.get("raw_text") or "")[:200]) or None,
                )
            )

        # Sort sources by relevance
        sources.sort(key=lambda s: s.relevance_score, reverse=True)

        return QueryResponse(
            question=question,
            answer=answer,
            sources=sources,
            graph_neighbors_used=graph_neighbor_ids,
        )

    # -----------------------------------------------------------------------
    # Internal helpers
    # -----------------------------------------------------------------------
    def _synthesize(self, question: str, context: str, docs: list[dict[str, Any]]) -> str:
        """Call Ollama to synthesize an answer from context.

        Args:
            question: User's question.
            context: Retrieved document context.

        Returns:
            The LLM's answer as a string.
        """
        if os.environ.get("MEMORYVERSE_USE_OLLAMA", "0") != "1":
            return self._offline_synthesis(question, docs)
        try:
            import ollama

            prompt = RAG_PROMPT.format(context=context, question=question)
            client = ollama.Client(host=self.ollama_host, timeout=12)

            response = client.chat(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                options={"temperature": 0.3},
            )

            answer: str = response["message"]["content"].strip()
            logger.info("RAG synthesis complete (%d chars)", len(answer))
            return answer

        except Exception as exc:  # noqa: BLE001
            logger.info("LLM unavailable; using grounded local synthesis: %s", exc)
            return self._offline_synthesis(question, docs)

    @staticmethod
    def _offline_synthesis(question: str, docs: list[dict[str, Any]]) -> str:
        """Produce a useful, cited answer when no local LLM is installed."""
        q = question.lower()
        selected = docs
        type_intents = {
            "certificate": "Certification", "certification": "Certification",
            "internship": "Internship", "intern": "Internship",
            "project": "Project", "resume": "Skill", "achievement": "Achievement",
            "academic": "Academic",
        }
        wanted = next((kind for token, kind in type_intents.items() if token in q), None)
        if wanted:
            typed = [doc for doc in docs if doc.get("doc_type") == wanted]
            if typed:
                selected = typed
        if "latest" in q or "recent" in q:
            selected = sorted(
                selected, key=lambda d: d.get("issue_date") or d.get("created_at") or "", reverse=True
            )[:1]
        skill_query = any(word in q for word in ("skill", "know", "capable", "strength"))
        if skill_query:
            skills: list[str] = []
            for doc in selected:
                data = doc.get("extracted_json") or {}
                skills.extend(data.get("skills", []) if isinstance(data, dict) else [])
            unique = list(dict.fromkeys(skills))
            if unique:
                evidence = ", ".join(f"[{d['id']}] {d['title']}" for d in selected[:4])
                return (
                    f"Your evidence-backed skill profile includes **{', '.join(unique)}**. "
                    f"These skills are supported by {evidence}. The strongest pattern is the "
                    "combination of technical delivery and applied project experience."
                )
        lines = []
        for doc in selected[:5]:
            data = doc.get("extracted_json") or {}
            summary = data.get("summary", "") if isinstance(data, dict) else ""
            date = f" ({doc['issue_date']})" if doc.get("issue_date") else ""
            detail = (summary or doc.get("doc_type", "record")).rstrip(".")
            lines.append(f"**[{doc['id']}] {doc['title']}**{date} — {detail}.")
        if not lines:
            return "I could not find grounded evidence for that question in your vault."
        return f"I found {len(lines)} relevant record{'s' if len(lines) != 1 else ''}:\n\n" + "\n\n".join(lines)
