# Architecture and AI Workflow

## System view

MemoryVerse separates the source of truth from the intelligence generated around it.

```mermaid
flowchart TB
    subgraph Experience
      UI["Identity cockpit"]
      SEARCH["Natural-language retrieval"]
      TL["Journey timeline"]
      MAP["Knowledge map"]
    end
    subgraph Intelligence
      EX["Metadata + entity extraction"]
      EMB["MemoryHash-384 embeddings"]
      REL["Relationship inference"]
      RAG["Grounded RAG synthesis"]
    end
    subgraph Storage
      FILES["Original files"]
      SQL["SQLite metadata"]
      VECTOR["Chroma vector DB"]
      GRAPH["NetworkX graph"]
    end
    UI --> EX
    EX --> FILES
    EX --> SQL
    EX --> EMB --> VECTOR
    EX --> REL --> GRAPH
    SEARCH --> VECTOR
    SEARCH --> GRAPH
    VECTOR --> RAG
    GRAPH --> RAG
    RAG --> SEARCH
    SQL --> TL
    GRAPH --> MAP
```

## Ingestion sequence

1. The file is saved to `data/originals` under a collision-safe name.
2. The parser extracts text. Scanned images use OCR.
3. The extraction layer classifies the document and identifies the title, date, organization, skills, named entities, and summary.
4. Metadata is persisted in SQLite; the original is never modified.
5. Title, summary, and skills are converted to a normalized 384-dimensional vector and upserted into Chroma.
6. The relationship engine compares the new record with existing evidence, creates typed edges, records a confidence score, and stores a human-readable reason.

## Retrieval sequence

1. The question is embedded with the same local vectorizer.
2. Chroma returns the nearest evidence.
3. The graph expands the result set with directly connected records.
4. Full records are fetched from SQLite and placed into a bounded context.
5. The answer layer synthesizes only from that context.
6. Every response includes document IDs, semantic relevance, excerpts, and original-file access.

## Reliability choice

Hackathon demos often fail because an external API key expires or a model begins downloading during evaluation. MemoryVerse uses a hybrid design:

- The default path is fully offline and deterministic.
- The vector database and RAG pipeline are real and inspectable.
- A local Ollama LLM can enhance extraction and prose when `MEMORYVERSE_USE_OLLAMA=1`.
- Any LLM failure automatically falls back to grounded local synthesis.

This trades some open-ended generation quality for a dramatically more reliable evaluation while preserving the complete AI architecture.

## Data model

`documents` stores source metadata, raw extracted text, original location, and structured JSON. `graph_edges` stores source, target, relationship type, confidence, and reasoning. Vector IDs equal document IDs, allowing citations to resolve across all three stores.

## Security boundary

The prototype binds the API to the local machine in normal use. Download requests are resolved and checked to ensure they remain inside `data/originals`, preventing arbitrary path access. Production would add authenticated user boundaries and encrypted storage.
