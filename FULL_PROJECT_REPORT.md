# MemoryVerse AI

## Complete Project Report, Technical Documentation, User Manual, and Visual Walkthrough

**Project category:** AI-powered Digital Identity System  
**Primary users:** Students, graduates, educators, and early-career professionals  
**Core promise:** “I never have to search through folders again.”  
**Prototype status:** Working local application  
**Interface:** Streamlit  
**Backend:** FastAPI  
**AI approach:** NLP extraction, local embeddings, vector search, knowledge mapping, and grounded RAG  

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Problem Statement](#2-problem-statement)
3. [Proposed Solution](#3-proposed-solution)
4. [Objectives and Scope](#4-objectives-and-scope)
5. [Major Modules](#5-major-modules)
6. [System Architecture](#6-system-architecture)
7. [AI and Retrieval Workflow](#7-ai-and-retrieval-workflow)
8. [Technology Stack](#8-technology-stack)
9. [Data Design](#9-data-design)
10. [Project Structure](#10-project-structure)
11. [Installation and One-Click Launch](#11-installation-and-one-click-launch)
12. [Complete User Manual](#12-complete-user-manual)
13. [Application Screenshots](#13-application-screenshots)
14. [API Reference](#14-api-reference)
15. [Testing and Validation](#15-testing-and-validation)
16. [Privacy, Security, and Reliability](#16-privacy-security-and-reliability)
17. [Evaluation-Criteria Alignment](#17-evaluation-criteria-alignment)
18. [Demo Script](#18-demo-script)
19. [Troubleshooting](#19-troubleshooting)
20. [Limitations and Future Roadmap](#20-limitations-and-future-roadmap)
21. [Conclusion](#21-conclusion)

---

## 1. Executive Summary

MemoryVerse AI is an intelligent digital identity system that transforms scattered academic and professional documents into a structured, connected, and naturally searchable personal knowledge repository.

Students accumulate certificates, resumes, project reports, internship letters, achievements, academic records, and portfolios across folders, email attachments, devices, and cloud drives. Traditional storage systems retain files but do not understand what those files reveal about a person's growth.

MemoryVerse solves this by:

- accepting multiple files in a single upload;
- preserving every original file;
- extracting titles, dates, organizations, skills, summaries, and entities;
- categorizing records automatically;
- creating semantic embeddings for natural-language retrieval;
- connecting related experiences through an explainable knowledge graph;
- generating a chronological journey timeline;
- answering questions using retrieved evidence and source citations.

The application is designed to run locally without requiring an API key or mandatory model download. An optional local Ollama model can enhance extraction and answer generation, while the reliable offline path remains available.

---

## 2. Problem Statement

A student's digital identity is fragmented.

Important evidence is commonly distributed across:

- desktop folders;
- email inboxes;
- cloud drives;
- messaging applications;
- learning portals;
- GitHub repositories;
- old phones and laptops.

This creates three core problems.

### 2.1 Manual organization

Users must remember where a document was stored, how it was named, and which folder contains it.

### 2.2 Missing relationships

A certificate may validate a skill later applied in a project and strengthened during an internship, but conventional storage platforms do not reveal that progression.

### 2.3 Slow retrieval

Filename search cannot reliably answer requests such as:

- “Which files prove my machine-learning experience?”
- “Show my latest resume.”
- “Which project is connected to my internship?”
- “What are my strongest evidence-backed skills?”

The problem is therefore not only storage. It is understanding, connection, and recall.

---

## 3. Proposed Solution

MemoryVerse treats every uploaded document as **evidence of identity**.

Instead of forcing the user to create folders, the system builds an intelligence layer around the original evidence:

1. Parse the original file.
2. Extract text and structured metadata.
3. Classify the document.
4. Identify skills and related entities.
5. Store the original and metadata.
6. Convert the record into a semantic vector.
7. Infer relationships with existing evidence.
8. Make the combined repository searchable through natural language.

The result is a living representation of a student's academic and professional journey.

---

## 4. Objectives and Scope

### 4.1 Primary objectives

- Eliminate manual document sorting.
- Support multiple-file ingestion.
- Preserve original formats.
- Automatically categorize academic and professional evidence.
- Identify skills, organizations, dates, and experience signals.
- Reveal relationships among documents.
- Provide semantic and natural-language search.
- Generate grounded answers with citations.
- Present growth through an understandable visual timeline.
- Keep the core experience private and locally executable.

### 4.2 Supported evidence

- PDF documents
- Microsoft Word documents (`.docx`)
- Text and Markdown files
- PNG, JPG, and JPEG images through OCR
- Public portfolio URLs through the API

### 4.3 Automatic categories

- Projects
- Skills and resumes
- Certifications
- Internships
- Achievements
- Academics

### 4.4 Current prototype boundary

The current version is a local, single-user prototype. Production deployment would require authenticated users, tenant isolation, encrypted cloud storage, background processing, malware scanning, and audit controls.

---

## 5. Major Modules

### 5.1 AI Data Ingestion

The ingestion module accepts one or multiple files. The batch endpoint supports up to 25 files per request.

Each file is:

- saved using a collision-safe filename;
- parsed according to its format;
- rejected cleanly if no readable content is found;
- processed independently so one invalid file does not discard an otherwise valid batch.

### 5.2 Intelligent Categorization

The extraction layer identifies:

- document category;
- human-readable title;
- issue or completion date;
- organization;
- skills;
- related entities;
- concise summary.

The result is validated using Pydantic before persistence.

### 5.3 Relationship Engine

The relationship engine evaluates:

- shared skills;
- semantic topic overlap;
- document-type rules;
- related organizations;
- career context.

Example relationship types include:

- `applies_certified_skill`
- `demonstrates_skill`
- `produced_project`
- `recognizes_work`
- `foundation_for`
- `shares_domain`

Every edge stores:

- source document;
- target document;
- relationship type;
- confidence score;
- human-readable reasoning.

### 5.4 Digital Journey Timeline

Dates extracted from documents are normalized by year and sorted chronologically. The interface presents the most recent milestone first, allowing the user to see progression from education to projects, internships, and professional readiness.

### 5.5 Smart Retrieval and Grounded RAG

Natural-language retrieval follows a retrieval-augmented generation workflow:

1. Embed the question.
2. Retrieve semantically similar evidence from ChromaDB.
3. Detect explicit intent such as project, internship, certificate, or resume.
4. Expand the retrieved set through knowledge-graph neighbors.
5. Fetch grounded source text from SQLite.
6. Generate an answer using only the available evidence.
7. Return document citations and retrieval-confidence scores.

### 5.6 Original File Access

AI metadata enriches the evidence but never replaces it. Users can download the original file directly from the Evidence Library.

---

## 6. System Architecture

```mermaid
flowchart TB
    U["User"] --> UI["Streamlit Identity Cockpit"]
    UI --> API["FastAPI Service"]

    API --> P["Format Parser / OCR"]
    P --> X["NLP Extraction and Classification"]
    X --> V["MemoryHash-384 Embeddings"]
    X --> R["Relationship Inference"]

    X --> SQL["SQLite Metadata Store"]
    V --> C["Chroma Vector Database"]
    R --> G["NetworkX Knowledge Graph"]
    API --> F["Original File Vault"]

    Q["Natural-Language Question"] --> C
    C --> E["Semantic Retrieval"]
    G --> E
    SQL --> E
    E --> A["Grounded RAG Answer"]
    A --> UI
    F --> UI
```

### 6.1 Architectural layers

| Layer | Responsibility |
|---|---|
| Experience | Dashboard, upload, search, timeline, graph, evidence access |
| API | Validation, orchestration, file handling, endpoints |
| Intelligence | NLP extraction, embeddings, relationship inference, RAG |
| Persistence | Original files, SQLite metadata, Chroma vectors |
| Visualization | Plotly charts, NetworkX graph layout, timeline interface |

---

## 7. AI and Retrieval Workflow

### 7.1 Ingestion sequence

```mermaid
sequenceDiagram
    participant User
    participant UI as Streamlit UI
    participant API as FastAPI
    participant AI as Extraction Layer
    participant DB as SQLite
    participant Vector as ChromaDB
    participant Graph as Knowledge Graph

    User->>UI: Select multiple files
    UI->>API: POST /ingest/batch
    loop For every file
        API->>AI: Parse and extract facts
        AI-->>API: Category, title, date, skills, summary
        API->>DB: Save structured record
        API->>Vector: Store semantic embedding
        API->>Graph: Infer explainable relationships
        API->>API: Preserve original
    end
    API-->>UI: Batch results and failures
```

### 7.2 Retrieval sequence

```mermaid
sequenceDiagram
    participant User
    participant API
    participant Vector as ChromaDB
    participant Graph
    participant DB as SQLite
    participant RAG

    User->>API: Ask a natural-language question
    API->>Vector: Semantic nearest-neighbor search
    Vector-->>API: Ranked evidence
    API->>Graph: Expand related evidence
    Graph-->>API: Neighbor documents
    API->>DB: Fetch source facts and text
    API->>RAG: Build bounded grounded context
    RAG-->>User: Answer + citations + confidence
```

### 7.3 Embedding strategy

The default embedding layer is `MemoryHash-384`, a normalized 384-dimensional local semantic feature representation.

Reasons for this design:

- no multi-gigabyte model download during judging;
- deterministic behavior;
- complete offline operation;
- compatible with Chroma cosine search;
- fast enough for interactive batch ingestion.

The architecture remains model-upgradable. A Sentence Transformer, hosted embedding API, or institutional model can replace the embedding function without changing document IDs or the overall retrieval pipeline.

### 7.4 Optional local LLM

Set the following environment variable before launch to enable local Ollama enhancement:

```text
MEMORYVERSE_USE_OLLAMA=1
```

If Ollama is unavailable, the system automatically uses the reliable local extraction and grounded synthesis path.

---

## 8. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.10+ |
| Frontend | Streamlit |
| Backend API | FastAPI |
| Validation | Pydantic |
| Server | Uvicorn |
| Relational storage | SQLite |
| Vector database | ChromaDB |
| Knowledge graph | NetworkX |
| Charts | Plotly |
| PDF parsing | PyMuPDF |
| Word parsing | python-docx |
| OCR | Tesseract through pytesseract |
| Image handling | Pillow |
| URL extraction | Requests and BeautifulSoup |
| Optional LLM | Ollama |
| Windows automation | Batch script |

---

## 9. Data Design

### 9.1 Documents table

| Field | Purpose |
|---|---|
| `id` | Stable primary key shared with the vector store |
| `title` | Extracted display title |
| `doc_type` | Automatic category |
| `issue_date` | Extracted date |
| `organization` | Issuer, university, or company |
| `raw_text` | Parsed source text |
| `file_path` | Original-file location or URL |
| `extracted_json` | Skills, entities, and summary |
| `created_at` | Ingestion timestamp |

### 9.2 Graph edges table

| Field | Purpose |
|---|---|
| `source_id` | Source document |
| `target_id` | Related document |
| `relation_type` | Typed relationship |
| `confidence` | Inference confidence from 0 to 1 |
| `reasoning` | Explanation shown to the user |

### 9.3 Storage locations

| Data | Location |
|---|---|
| Original files | `data/originals/` |
| SQLite database | `data/memoryverse.db` |
| Chroma vectors | `data/chroma/` |
| Screenshot documentation | `docs/screenshots/` |

The distributed project starts with an empty vault. No user records or demo records are preloaded.

---

## 10. Project Structure

```text
MemoryVerse/
├── backend/
│   ├── main.py
│   ├── models.py
│   ├── graph/
│   │   └── knowledge_graph.py
│   ├── ingestion/
│   │   ├── extractor.py
│   │   └── parsers.py
│   ├── query/
│   │   └── rag_engine.py
│   └── storage/
│       ├── database.py
│       └── vector_store.py
├── frontend/
│   └── app.py
├── data/
│   ├── originals/
│   └── chroma/
├── docs/
│   └── screenshots/
├── .streamlit/
│   └── config.toml
├── requirements.txt
├── run_backend.py
├── run_frontend.py
├── setup_check.py
├── start_memoryverse.bat
└── FULL_PROJECT_REPORT.md
```

---

## 11. Installation and One-Click Launch

### 11.1 Prerequisite

Install Python 3.10 or newer. Python 3.12 is recommended.

### 11.2 Recommended Windows launch

Double-click:

```text
start_memoryverse.bat
```

The launcher automatically:

1. finds an installed Python interpreter;
2. creates `.memoryverse_venv`;
3. installs all dependencies;
4. creates local data folders;
5. starts the FastAPI intelligence engine;
6. waits for the health endpoint;
7. starts the Streamlit interface;
8. opens the application in the browser.

### 11.3 Application addresses

| Service | Address |
|---|---|
| User interface | `http://127.0.0.1:8501` |
| Backend API | `http://127.0.0.1:8000` |
| Interactive API docs | `http://127.0.0.1:8000/docs` |

### 11.4 Manual launch

```powershell
python -m venv .memoryverse_venv
.\.memoryverse_venv\Scripts\python.exe -m pip install -r requirements.txt
.\.memoryverse_venv\Scripts\python.exe run_backend.py
```

Open another terminal:

```powershell
.\.memoryverse_venv\Scripts\python.exe run_frontend.py
```

---

## 12. Complete User Manual

### 12.1 First launch

1. Double-click `start_memoryverse.bat`.
2. Wait for first-time dependency installation.
3. The application opens automatically.
4. The new vault is empty and ready for the user's evidence.

### 12.2 Upload multiple files

1. Open **Add evidence**.
2. Click **Upload**.
3. Select several files together using `Ctrl` or `Shift`.
4. Supported formats are PDF, DOCX, TXT, MD, PNG, JPG, and JPEG.
5. Click **Understand and add all**.
6. Wait for parsing, extraction, embedding, connection, and indexing.
7. Review the category and skill count returned for each file.

Up to 25 files may be processed in one batch.

### 12.3 Review the overview

Open **Overview** to see:

- total evidence;
- inferred connections;
- verified skills;
- journey year range;
- evidence distribution by category;
- skill constellation;
- recent evidence.

### 12.4 Ask questions

1. Open **Ask your vault**.
2. Choose a suggested question or enter a custom one.
3. Click **Ask MemoryVerse**.
4. Read the grounded answer.
5. Review the Evidence Trail to see the documents used.

Recommended questions:

- “What are my strongest skills?”
- “Show my AI projects.”
- “What is my latest resume?”
- “Which documents prove my Python experience?”
- “How did my internship build on my projects?”
- “Show all my certificates.”

### 12.5 Review the journey

Open **Journey** to view dated milestones in reverse chronological order. Missing dates are not invented; only evidence with an extracted year appears.

### 12.6 Explore connections

Open **Connections** to inspect the knowledge graph.

- Node color represents category.
- Node size increases with the number of connections.
- Lines represent inferred relationships.
- Explanations and confidence are shown below the graph.

### 12.7 Find and download originals

1. Open **Evidence library**.
2. Search by title, organization, skill, or category.
3. Filter using the category selector.
4. Click **Original** to retrieve the untouched source file.

### 12.8 Add more evidence later

New files are added to the existing identity repository. Their embeddings and relationships are created against all previously uploaded records, allowing the system's understanding to grow over time.

---

## 13. Application Screenshots

The screenshots below were captured from the working application using a temporary fictional data set. That temporary vault data was removed after documentation; the distributed application remains empty-first.

### 13.1 Overview

The dashboard summarizes evidence, relationships, skills, journey range, categories, and recent activity.

![MemoryVerse Overview](docs/screenshots/01_overview.png)

### 13.2 Ask Your Vault

Semantic retrieval produces a grounded answer and an evidence trail with document-level citations.

![MemoryVerse Grounded Search](docs/screenshots/02_ask_vault.png)

### 13.3 Journey Timeline

Extracted dates reconstruct the student's growth from certification and academics through project work, internship, and resume readiness.

![MemoryVerse Journey Timeline](docs/screenshots/03_journey.png)

### 13.4 Knowledge Connections

The knowledge graph exposes relationships among certifications, projects, internships, skills, and academic evidence.

![MemoryVerse Knowledge Graph](docs/screenshots/04_connections.png)

### 13.5 Evidence Library

The library combines automatic metadata with search, category filters, and original-file access.

![MemoryVerse Evidence Library](docs/screenshots/05_evidence_library.png)

### 13.6 Multi-File Evidence Upload

The ingestion screen makes the five-stage intelligence pipeline understandable: Parse, Extract, Embed, Connect, and Index.

![MemoryVerse Add Evidence](docs/screenshots/06_add_evidence.png)

---

## 14. API Reference

### 14.1 Health and profile

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Service, graph, and vector-store status |
| `GET` | `/profile` | Skills, categories, organizations, and identity strength |

### 14.2 Ingestion

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/ingest` | Upload and process one file |
| `POST` | `/ingest/batch` | Process up to 25 files together |
| `POST` | `/ingest/url` | Ingest a public portfolio URL |

### 14.3 Documents

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/documents` | List all evidence |
| `GET` | `/documents/{id}` | Retrieve one structured record |
| `GET` | `/documents/{id}/download` | Download the original |
| `DELETE` | `/documents/{id}` | Delete a document and its relationships |
| `GET` | `/documents/search/{query}` | Keyword search |

### 14.4 Intelligence

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/search/semantic?q=` | Vector similarity search |
| `POST` | `/query/json` | RAG answer with citations |
| `GET` | `/graph` | Knowledge-graph nodes and edges |
| `GET` | `/graph/export` | Interactive graph export |
| `GET` | `/timeline` | Chronologically sorted milestones |

### 14.5 Example query

```http
POST /query/json
Content-Type: application/json

{
  "question": "Which files prove my machine learning experience?"
}
```

Example response shape:

```json
{
  "question": "Which files prove my machine learning experience?",
  "answer": "I found relevant evidence...",
  "sources": [
    {
      "doc_id": 4,
      "title": "Machine Learning Engineering Internship",
      "doc_type": "Internship",
      "relevance_score": 0.92,
      "excerpt": "Built a document classification pipeline..."
    }
  ],
  "graph_neighbors_used": [2, 3]
}
```

---

## 15. Testing and Validation

### 15.1 Verified flows

- Empty vault startup
- Multiple-file batch upload
- Partial batch failure reporting
- PDF, DOCX, TXT, Markdown, and image dispatch
- Category extraction
- Date and organization extraction
- Skill identification
- SQLite persistence
- Vector indexing
- Knowledge-graph relationship creation
- Semantic search
- Cross-document RAG answer
- Source citations
- Original-file download
- Timeline sorting by extracted year
- Python syntax compilation
- Dependency preflight
- Browser rendering across all six pages

### 15.2 Batch-ingestion validation

The batch workflow was tested with a certificate and an AI project uploaded together. The system:

- processed both files;
- categorized them separately;
- created embeddings;
- connected shared Python and machine-learning evidence;
- answered a question using both source documents.

### 15.3 Reliability behavior

- Unsupported files return a readable error.
- Empty files are rejected.
- Duplicate filenames receive safe suffixes.
- Batch ingestion reports successful and failed files independently.
- Natural-language questions without evidence return a safe empty-vault message.
- If Ollama is unavailable, local grounded synthesis continues.

---

## 16. Privacy, Security, and Reliability

### 16.1 Local-first privacy

- The backend binds to `127.0.0.1`.
- Original files remain on the user's computer.
- Metadata is stored in local SQLite.
- Vectors are stored in local ChromaDB.
- No API key is required.
- No mandatory document transmission occurs.

### 16.2 Original-file protection

Download paths are resolved and verified to remain inside `data/originals`, preventing arbitrary filesystem downloads.

### 16.3 Grounding

The answer engine is instructed to use retrieved evidence only. Each answer exposes its evidence trail, reducing unsupported claims and making the result useful in interviews or portfolio reviews.

### 16.4 Production recommendations

A production version should add:

- authentication and authorization;
- per-user tenant isolation;
- encryption at rest;
- antivirus and file-type validation;
- upload-size policies;
- background job queues;
- audit logs;
- data export and deletion controls;
- signed credential verification;
- consent-based portfolio sharing.

---

## 17. Evaluation-Criteria Alignment

### 17.1 AI organization, categorization, and retrieval — 40%

- Zero-folder batch ingestion
- Six automatic categories
- Structured metadata
- Semantic search
- Grounded answers
- Direct source citations
- Original-file access

### 17.2 AI/ML techniques — 25%

- NLP extraction
- 384-dimensional embeddings
- Chroma vector database
- Cosine semantic retrieval
- Intent-aware ranking
- Knowledge-graph expansion
- Retrieval-augmented generation
- Optional local LLM

### 17.3 Innovation, usefulness, and UX — 20%

- Identity cockpit rather than a file manager
- Evidence-backed skill profile
- Explainable relationship graph
- Growth timeline
- Multi-file ingestion
- Private local operation
- One-click Windows launcher

### 17.4 Clarity of explanation — 15%

- Complete project report
- Architecture diagrams
- AI workflow diagrams
- User manual
- API reference
- Screenshots of every page
- Testing and troubleshooting documentation

---

## 18. Demo Script

### 18.1 Recommended 90-second demonstration

1. Launch the project with `start_memoryverse.bat`.
2. Open **Add evidence**.
3. Select a certificate, resume, project report, and internship letter together.
4. Click **Understand and add all**.
5. Open **Overview** and point to categories and verified skills.
6. Open **Ask your vault**.
7. Ask: “Which documents prove my machine-learning experience?”
8. Show the grounded answer and evidence trail.
9. Open **Connections** and explain the certificate → project → internship progression.
10. Open **Journey** to show growth over time.
11. Open **Evidence library** and retrieve an original.

### 18.2 Closing line

> MemoryVerse does not ask students to remember where their story is stored. It remembers for them.

---

## 19. Troubleshooting

### 19.1 Python not found

Install Python 3.10–3.12 from `python.org`, enable **Add Python to PATH**, and rerun the launcher.

### 19.2 Virtual environment is damaged

The launcher validates `.memoryverse_venv\Scripts\python.exe` and recreates the environment automatically when it is invalid.

### 19.3 Backend does not start

Run:

```powershell
.\.memoryverse_venv\Scripts\python.exe setup_check.py
```

Then inspect:

```text
http://127.0.0.1:8000/health
```

### 19.4 Image text is not extracted

Image OCR requires the Tesseract desktop binary. PDF, DOCX, TXT, and Markdown ingestion remain available without it.

### 19.5 Ask button is disabled

Upload at least one document and enter or select a question.

### 19.6 A file is missing from the timeline

The timeline only displays documents containing a detectable year. The file remains searchable in the Evidence Library.

### 19.7 Port already in use

The Windows launcher clears existing listeners on ports 8000 and 8501 before starting MemoryVerse.

---

## 20. Limitations and Future Roadmap

### 20.1 Current limitations

- Single local user
- Heuristic date normalization
- OCR quality depends on image clarity and Tesseract availability
- No institutional credential verification
- No cloud synchronization
- No background queue for very large batches
- Local embedding quality is intentionally optimized for reliability and speed

### 20.2 Future roadmap

#### Phase 1: Identity verification

- Digital credential signatures
- Institution-issued verification
- Duplicate-document detection
- Trust and authenticity scores

#### Phase 2: Connected portfolio

- GitHub connector
- LinkedIn import
- Learning-management-system integration
- Shareable recruiter views
- Privacy controls per document

#### Phase 3: Career intelligence

- Career-path recommendations
- Skill-gap analysis
- Resume generation from verified evidence
- Interview preparation grounded in projects
- Role-fit comparison

#### Phase 4: Production scale

- Multi-user authentication
- Encrypted object storage
- Background workers
- Managed vector database
- Monitoring and audit logs
- Mobile application

---

## 21. Conclusion

MemoryVerse AI demonstrates that a digital identity system can do more than retain files.

It can understand what each record represents, connect evidence across years, reveal verified skills, reconstruct personal growth, and answer natural-language questions with traceable sources.

The strongest product insight is straightforward:

> Students should not have to remember a folder structure to understand or present their own journey.

MemoryVerse converts fragmented evidence into a coherent, searchable, and defensible identity—while keeping the original documents available and under the user's control.

---

**End of Report**
