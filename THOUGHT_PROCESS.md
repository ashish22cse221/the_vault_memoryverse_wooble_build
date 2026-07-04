# Product Thought Process

## Problem insight

Students do not have a file-storage problem; they have a meaning and recall problem. The same skill may appear in a course certificate, a project, an internship letter, and a resume, but folders cannot explain that progression.

The product therefore treats each document as **evidence of identity**, not merely a file.

## Design principles

1. **Zero filing work.** Uploading is the only organizational action required.
2. **Evidence before claims.** Every skill and answer traces back to source documents.
3. **The original is sacred.** Intelligence enriches files but never replaces them.
4. **Connections create the story.** A graph reveals progression that a flat list misses.
5. **The demo must always work.** Core intelligence is local, private, and dependency-light.

## User journey

The home screen answers “What does my identity look like?” with evidence, skills, connections, and journey span. Natural search answers “Where is that thing?” The timeline answers “How have I grown?” The graph answers “How is it all connected?” The evidence library always returns the untouched original.

## AI decisions

### Categorization and extraction

A hybrid NLP layer uses weighted document cues plus entity and skill dictionaries to produce a validated structured record. It is deterministic enough for demo reliability. An optional local LLM path can improve nuance without becoming a single point of failure.

### Embeddings and semantic search

Documents and questions share a normalized 384-dimensional feature space. Chroma performs cosine nearest-neighbor search, allowing queries such as “proof that I can build AI systems” to retrieve projects and internships even when the filenames do not contain those words.

### Knowledge mapping

Relationships combine shared skills, semantic overlap, and type-aware rules. Each edge is typed, scored, and explained. This makes the AI legible rather than presenting a mysterious graph.

### Grounded RAG

Retrieval first selects semantic matches, then expands through graph neighbors. Answer generation is constrained to that evidence and returns explicit source citations. This reduces hallucination and gives the student something defensible in an interview.

## Evaluation alignment

- **40% organization and retrieval:** automatic ingestion, six-category classification, semantic search, RAG citations, original downloads.
- **25% AI/ML:** embeddings, Chroma vector DB, NLP extraction, graph inference, optional local LLM.
- **20% usefulness and UX:** immediate demo journey, identity dashboard, one-click launcher, natural search, visual timeline.
- **15% clarity:** README, architecture diagram, explainable confidence, and this decision record.

## Demo narrative (90 seconds)

Start on Overview and point to the evidence-backed skill profile. Ask “Which documents prove my machine learning experience?” Show citations. Open Connections and explain the certification → project → internship → achievement chain. Open the latest resume from Evidence library. Close with: **MemoryVerse does not ask students to remember where their story is stored. It remembers for them.**

## Future roadmap

Multi-user authentication, cloud object storage, multilingual OCR, institution verification, credential signatures, GitHub/LinkedIn connectors, background ingestion, skill-gap recommendations, shareable portfolio views, and privacy-controlled recruiter access.
