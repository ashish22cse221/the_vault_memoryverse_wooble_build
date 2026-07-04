# MemoryVerse AI

> Your files are fragments. Here, they become a story.

MemoryVerse is an AI-powered digital identity system for students. It converts scattered certificates, resumes, project reports, internship letters, portfolios, and achievements into a structured, connected, and naturally searchable personal knowledge repository—while preserving every original file.

## Run the demo

### Windows: one click

Double-click **`start_memoryverse.bat`**. On the first run it creates an isolated environment, installs the required packages, starts the API, and opens the interface.

The vault starts empty. Select multiple files in **Add evidence**, upload them as one batch, then ask questions across the combined evidence.

No API key, Ollama installation, or model download is required.

### Manual

```powershell
python -m venv venv
venv\Scripts\python -m pip install -r requirements.txt
venv\Scripts\python run_backend.py
```

In a second terminal:

```powershell
venv\Scripts\python run_frontend.py
```

Open `http://127.0.0.1:8501`. API documentation is at `http://127.0.0.1:8000/docs`.

## The defining demo

1. Open **Ask your vault**.
2. Ask: `Which documents prove my machine learning experience?`
3. Show the grounded answer, semantic scores, and cited evidence.
4. Open **Connections** to show how a certification leads to a project, internship, and achievement.
5. Open **Evidence library** and download the untouched original.

The moment is simple: **“I never have to search through folders again.”**

## What is implemented

| Challenge module | Implementation |
|---|---|
| AI data ingestion | PDF, DOCX, TXT/Markdown, images with OCR, and public URLs |
| Intelligent categorization | Hybrid NLP classification into Projects, Skills, Certifications, Internships, Achievements, and Academics |
| Entity extraction | Dates, organizations, skills, titles, summaries, and related entities |
| Relationship engine | Explainable knowledge graph with relation type, reasoning, and confidence |
| Digital journey | Automatically extracted and ordered visual timeline |
| Smart retrieval | Semantic vector search, graph expansion, grounded generation, and source citations |
| Original preservation | Immutable local originals with direct download from every result |
| Privacy | Local SQLite, local Chroma vector database, and no required cloud service |

## AI workflow

```mermaid
flowchart LR
    A["Original evidence<br>PDF · DOCX · Image · URL"] --> B["Parsing & OCR"]
    B --> C["Hybrid NLP / optional local LLM"]
    C --> D["Structured identity facts"]
    D --> E["SQLite metadata"]
    D --> F["384-d semantic embedding"]
    D --> G["Knowledge graph"]
    F --> H["Chroma vector search"]
    G --> I["Graph expansion"]
    H --> J["Grounded RAG answer"]
    I --> J
    J --> K["Answer + citations + original"]
```

The default `MemoryHash-384` embedding layer is deterministic and local, so the evaluator never waits for a multi-gigabyte model download. Set `MEMORYVERSE_USE_OLLAMA=1` to enhance extraction and answer synthesis through a local Ollama model; if it is unavailable, the grounded offline path remains functional.

## Technical design

- **Frontend:** Streamlit + Plotly
- **API:** FastAPI + Pydantic
- **Metadata:** SQLite
- **Vector database:** ChromaDB
- **Embeddings:** local 384-dimensional semantic feature hashing
- **Knowledge mapping:** NetworkX directed graph
- **Document intelligence:** deterministic NLP with optional Ollama enhancement
- **Parsers:** PyMuPDF, python-docx, Tesseract OCR, BeautifulSoup

## API surface

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/ingest` | Understand and index an uploaded original |
| `POST` | `/ingest/url` | Ingest a public portfolio link |
| `GET` | `/documents` | List structured evidence |
| `GET` | `/documents/{id}/download` | Retrieve the original file |
| `GET` | `/search/semantic?q=` | Vector similarity search |
| `POST` | `/query/json` | RAG answer with citations |
| `GET` | `/graph` | Identity knowledge graph |
| `GET` | `/timeline` | Chronological journey |
| `GET` | `/profile` | Aggregated identity intelligence |

See [ARCHITECTURE.md](ARCHITECTURE.md) for system decisions and [THOUGHT_PROCESS.md](THOUGHT_PROCESS.md) for the submission narrative.

## Privacy and production path

This prototype is local and single-user. A production deployment should add authentication, per-user tenant isolation, encrypted object storage, malware scanning, background ingestion queues, OCR confidence review, consent controls, and deletion/audit workflows.

## License

Built as an educational prototype for the Wooble Digital Identity challenge.
