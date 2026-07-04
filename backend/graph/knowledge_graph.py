"""
MemoryVerse AI - Knowledge Graph Engine
Builds and manages a NetworkX graph of documents and their relationships.
Supports relationship inference via Ollama and export via pyvis.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

import networkx as nx

from backend.ingestion.extractor import infer_relationships
from backend.storage.database import (
    get_all_documents,
    get_all_edges,
    insert_edge,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Colour palette — one colour per doc_type for visualization
# ---------------------------------------------------------------------------
DOC_TYPE_COLORS: dict[str, str] = {
    "Project":       "#4e79a7",
    "Skill":         "#f28e2b",
    "Certification": "#e15759",
    "Internship":    "#76b7b2",
    "Achievement":   "#59a14f",
    "Academic":      "#edc948",
}
DEFAULT_COLOR = "#b07aa1"


class KnowledgeGraph:
    """NetworkX-backed knowledge graph for MemoryVerse documents.

    The graph is directed (DiGraph). Each node represents a document;
    each edge represents an inferred or manually defined relationship.

    Usage:
        kg = KnowledgeGraph()
        kg.load_from_db()          # populate from SQLite on startup
        kg.add_node(...)           # after ingesting a new document
        kg.infer_and_add_edges(...)
    """

    def __init__(self) -> None:
        self._graph: nx.DiGraph = nx.DiGraph()

    # -----------------------------------------------------------------------
    # Node operations
    # -----------------------------------------------------------------------
    def add_node(
        self,
        doc_id: int,
        doc_type: str,
        label: str,
        date: str | None = None,
        organization: str | None = None,
        summary: str = "",
    ) -> None:
        """Add or update a document node in the graph.

        Args:
            doc_id: Unique document ID (used as node key).
            doc_type: Document category (Project, Skill, etc.).
            label: Human-readable node label (usually the title).
            date: Issue date string (optional).
            organization: Issuing organization (optional).
            summary: Short summary string (optional).
        """
        color = DOC_TYPE_COLORS.get(doc_type, DEFAULT_COLOR)
        self._graph.add_node(
            doc_id,
            doc_type=doc_type,
            label=label,
            date=date or "",
            organization=organization or "",
            summary=summary,
            color=color,
        )
        logger.debug("Graph node added/updated: id=%d type=%s label='%s'", doc_id, doc_type, label)

    def remove_node(self, doc_id: int) -> None:
        """Remove a node (and all its edges) from the graph."""
        if self._graph.has_node(doc_id):
            self._graph.remove_node(doc_id)
            logger.info("Removed graph node id=%d", doc_id)

    # -----------------------------------------------------------------------
    # Edge operations
    # -----------------------------------------------------------------------
    def add_edge(
        self,
        source_id: int,
        target_id: int,
        relation_type: str,
        confidence: float,
        reasoning: str = "",
    ) -> None:
        """Add a directed edge between two document nodes.

        Args:
            source_id: ID of the source document.
            target_id: ID of the target document.
            relation_type: Relationship label.
            confidence: Float 0-1 indicating inference confidence.
            reasoning: LLM explanation for the relationship.
        """
        if source_id == target_id:
            return  # no self-loops

        self._graph.add_edge(
            source_id,
            target_id,
            relation_type=relation_type,
            confidence=round(confidence, 3),
            reasoning=reasoning,
        )
        logger.debug(
            "Graph edge: %d -[%s]-> %d (conf=%.2f)",
            source_id, relation_type, target_id, confidence,
        )

    # -----------------------------------------------------------------------
    # Queries
    # -----------------------------------------------------------------------
    def get_related(self, doc_id: int) -> list[dict[str, Any]]:
        """Return all documents directly connected to the given node.

        Both outgoing and incoming edges are included.

        Args:
            doc_id: The document to find relations for.

        Returns:
            List of dicts with keys: doc_id, label, relation_type,
            direction ('out'/'in'), confidence, reasoning.
        """
        results: list[dict[str, Any]] = []

        if not self._graph.has_node(doc_id):
            return results

        # Outgoing edges
        for _, target, data in self._graph.out_edges(doc_id, data=True):
            node_data = self._graph.nodes[target]
            results.append({
                "doc_id":        target,
                "label":         node_data.get("label", str(target)),
                "doc_type":      node_data.get("doc_type", ""),
                "relation_type": data.get("relation_type", ""),
                "direction":     "out",
                "confidence":    data.get("confidence", 0.0),
                "reasoning":     data.get("reasoning", ""),
            })

        # Incoming edges
        for source, _, data in self._graph.in_edges(doc_id, data=True):
            node_data = self._graph.nodes[source]
            results.append({
                "doc_id":        source,
                "label":         node_data.get("label", str(source)),
                "doc_type":      node_data.get("doc_type", ""),
                "relation_type": data.get("relation_type", ""),
                "direction":     "in",
                "confidence":    data.get("confidence", 0.0),
                "reasoning":     data.get("reasoning", ""),
            })

        return results

    def get_neighbor_ids(self, doc_id: int, depth: int = 1) -> list[int]:
        """Return IDs of all nodes within 'depth' hops of doc_id (undirected)."""
        if not self._graph.has_node(doc_id):
            return []

        undirected = self._graph.to_undirected()
        neighbors: set[int] = set()

        frontier = {doc_id}
        for _ in range(depth):
            next_frontier: set[int] = set()
            for node in frontier:
                for nbr in undirected.neighbors(node):
                    if nbr != doc_id and nbr not in neighbors:
                        next_frontier.add(nbr)
            neighbors.update(next_frontier)
            frontier = next_frontier

        return list(neighbors)

    # -----------------------------------------------------------------------
    # Relationship inference
    # -----------------------------------------------------------------------
    def infer_and_add_edges(
        self,
        new_doc_id: int,
        new_doc_summary: str,
        model: str = "llama3.1:8b",
        ollama_host: str = "http://localhost:11434",
        db_path: str | None = None,
    ) -> list[dict[str, Any]]:
        """Use the LLM to infer relationships between a new doc and existing docs.

        Inferred edges are added to the in-memory graph AND persisted to SQLite.

        Args:
            new_doc_id: ID of the newly ingested document.
            new_doc_summary: Summary text of the new document.
            model: Ollama model name.
            ollama_host: Ollama base URL.
            db_path: SQLite database path (uses default if None).

        Returns:
            List of relationship dicts that were added.
        """
        # Build candidate list from current graph nodes
        candidates: list[dict[str, Any]] = []
        for node_id, node_data in self._graph.nodes(data=True):
            if node_id != new_doc_id:
                candidates.append({
                    "id":       node_id,
                    "title":    node_data.get("label", ""),
                    "doc_type": node_data.get("doc_type", ""),
                    "summary":  node_data.get("summary", ""),
                })

        if not candidates:
            logger.info("No candidates for relationship inference (graph is empty or has 1 node)")
            return []

        new_node = self._graph.nodes.get(new_doc_id, {})
        relationship_context = (
            f"{new_node.get('doc_type', '')} {new_node.get('label', '')}. "
            f"{new_doc_summary}"
        )
        relationships = infer_relationships(
            new_doc_id=new_doc_id,
            new_doc_summary=relationship_context,
            candidates=candidates,
            model=model,
            ollama_host=ollama_host,
        )

        added: list[dict[str, Any]] = []
        for rel in relationships:
            try:
                related_id = int(rel["related_id"])
                relation_type = str(rel.get("relation_type", "related_to"))
                confidence = float(rel.get("confidence_0_to_1", 0.5))
                reasoning = str(rel.get("reasoning", ""))

                if confidence < 0.4:
                    continue

                self.add_edge(new_doc_id, related_id, relation_type, confidence, reasoning)

                # Persist to SQLite
                kwargs = {}
                if db_path:
                    kwargs["db_path"] = db_path
                insert_edge(
                    source_id=new_doc_id,
                    target_id=related_id,
                    relation_type=relation_type,
                    confidence=confidence,
                    reasoning=reasoning,
                    **kwargs,
                )
                added.append(rel)

            except (KeyError, ValueError, TypeError) as exc:
                logger.warning("Skipping malformed relationship %s: %s", rel, exc)

        logger.info("Added %d edges for doc_id=%d", len(added), new_doc_id)
        return added

    # -----------------------------------------------------------------------
    # Serialization / export
    # -----------------------------------------------------------------------
    def get_graph_data(self) -> dict[str, Any]:
        """Return graph data as a JSON-serializable dict for the frontend.

        Returns:
            Dict with 'nodes' (list) and 'edges' (list).
            Each node: {id, label, doc_type, date, organization, color, degree}
            Each edge: {source, target, relation_type, confidence, reasoning}
        """
        nodes = []
        for node_id, data in self._graph.nodes(data=True):
            nodes.append({
                "id":           node_id,
                "label":        data.get("label", str(node_id)),
                "doc_type":     data.get("doc_type", ""),
                "date":         data.get("date", ""),
                "organization": data.get("organization", ""),
                "color":        data.get("color", DEFAULT_COLOR),
                "degree":       self._graph.degree(node_id),
                "summary":      data.get("summary", ""),
            })

        edges = []
        for source, target, data in self._graph.edges(data=True):
            edges.append({
                "source":        source,
                "target":        target,
                "relation_type": data.get("relation_type", ""),
                "confidence":    data.get("confidence", 0.0),
                "reasoning":     data.get("reasoning", ""),
            })

        return {
            "nodes":      nodes,
            "edges":      edges,
            "node_count": len(nodes),
            "edge_count": len(edges),
        }

    def export_pyvis(self, output_path: str = "graph.html") -> str:
        """Export the graph as an interactive pyvis HTML file.

        Args:
            output_path: Where to write the HTML file.

        Returns:
            The output path (same as input).
        """
        try:
            from pyvis.network import Network

            net = Network(
                height="750px",
                width="100%",
                bgcolor="#1a1a2e",
                font_color="white",
                directed=True,
            )
            net.set_options("""
            {
              "physics": {
                "enabled": true,
                "solver": "forceAtlas2Based",
                "forceAtlas2Based": {
                  "gravitationalConstant": -50,
                  "centralGravity": 0.01,
                  "springLength": 150
                },
                "minVelocity": 0.75
              },
              "interaction": {
                "hover": true,
                "tooltipDelay": 200
              }
            }
            """)

            # Add nodes
            for node_id, data in self._graph.nodes(data=True):
                label = data.get("label", str(node_id))
                if len(label) > 30:
                    label = label[:27] + "..."

                tooltip = (
                    f"<b>{data.get('label', '')}</b><br>"
                    f"Type: {data.get('doc_type', '')}<br>"
                    f"Date: {data.get('date', 'N/A')}<br>"
                    f"Org: {data.get('organization', 'N/A')}"
                )
                net.add_node(
                    node_id,
                    label=label,
                    color=data.get("color", DEFAULT_COLOR),
                    title=tooltip,
                    size=20 + self._graph.degree(node_id) * 3,
                )

            # Add edges
            for source, target, data in self._graph.edges(data=True):
                relation = data.get("relation_type", "related_to")
                conf = data.get("confidence", 0.5)
                tooltip = (
                    f"<b>{relation}</b><br>"
                    f"Confidence: {conf:.0%}<br>"
                    f"{data.get('reasoning', '')}"
                )
                net.add_edge(
                    source,
                    target,
                    label=relation,
                    title=tooltip,
                    width=1 + conf * 3,
                    arrows="to",
                )

            # Ensure output directory exists
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            net.save_graph(output_path)
            logger.info("Exported pyvis graph to '%s'", output_path)
            return output_path

        except ImportError as exc:
            raise RuntimeError("pyvis not installed. Run: pip install pyvis") from exc

    # -----------------------------------------------------------------------
    # DB sync
    # -----------------------------------------------------------------------
    def load_from_db(self, db_path: str | None = None) -> None:
        """Populate the in-memory graph from the SQLite database.

        Should be called once on application startup.

        Args:
            db_path: Optional path to SQLite file; uses default if None.
        """
        kwargs: dict[str, Any] = {}
        if db_path:
            kwargs["db_path"] = db_path

        documents = get_all_documents(**kwargs)
        edges = get_all_edges(**kwargs)

        for doc in documents:
            extracted = doc.get("extracted_json") or {}
            if isinstance(extracted, str):
                import json
                try:
                    extracted = json.loads(extracted)
                except Exception:
                    extracted = {}

            self.add_node(
                doc_id=doc["id"],
                doc_type=doc.get("doc_type", "Academic"),
                label=doc.get("title", "Untitled"),
                date=doc.get("issue_date"),
                organization=doc.get("organization"),
                summary=extracted.get("summary", "") if isinstance(extracted, dict) else "",
            )

        for edge in edges:
            self.add_edge(
                source_id=edge["source_id"],
                target_id=edge["target_id"],
                relation_type=edge.get("relation_type", "related_to"),
                confidence=edge.get("confidence", 0.5),
                reasoning=edge.get("reasoning", ""),
            )

        logger.info(
            "Loaded graph from DB: %d nodes, %d edges",
            self._graph.number_of_nodes(),
            self._graph.number_of_edges(),
        )

    # -----------------------------------------------------------------------
    # Stats
    # -----------------------------------------------------------------------
    def stats(self) -> dict[str, Any]:
        """Return basic graph statistics."""
        return {
            "node_count":       self._graph.number_of_nodes(),
            "edge_count":       self._graph.number_of_edges(),
            "is_connected":     nx.is_weakly_connected(self._graph) if self._graph.number_of_nodes() > 0 else False,
            "density":          round(nx.density(self._graph), 4),
        }
