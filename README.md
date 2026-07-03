# MemoryVerse AI

An AI-powered Digital Identity System that ingests personal documents (certificates, resumes, project reports, internship letters, portfolios) and organizes, categorizes, connects, and makes them searchable via natural language.

---

## Features

- **Document Ingestion**: Upload PDFs, DOCX files, images (OCR), or scrape URLs
- **AI Extraction**: Automatically extracts structured metadata (type, title, date, organization, skills) using a local LLM via Ollama
- **Semantic Search**: Vector embeddings stored in Chroma for fast similarity search
- **Knowledge Graph**: Automatically infers relationships between documents and visualizes them
- **Timeline View**: Interactive plotly chart showing your document history
- **RAG Chat**: Ask natural language questions about your document collection

---

## Tech Stack

| Component | Library |
|-----------|---------|
| PDF Parsing | PyMuPDF (fitz) |
| DOCX Parsing | python-docx |
| OCR | pytesseract + Tesseract |
| LLM | Ollama (llama3.1:8b or qwen2.5:7b) |
| Embeddings | sentence-transformers |
| Vector DB | ChromaDB |
| Knowledge Graph | NetworkX + pyvis |
| Metadata Store | SQLite |
| Backend API | FastAPI |
| Frontend | Streamlit |
| Timelines | Plotly |

---

## Setup

### 1. Prerequisites

- Python 3.10+
- [Ollama](https://ollama.ai/) installed and running
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) installed (for image OCR)

### 2. Pull an Ollama model

```bash
ollama pull llama3.1:8b
# or
ollama pull qwen2.5:7b
```

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 4. Start the backend

```bash
cd backend
uvicorn main:app --reload --port 8000
```

### 5. Start the frontend

```bash
cd frontend
streamlit run app.py
```

Open your browser at `http://localhost:8501`

---

## Directory Structure

```
MemoryVerse_AI/
├── requirements.txt
├── README.md
├── .gitignore
├── data/
│   ├── originals/          # Uploaded files stored here
│   └── memoryverse.db      # SQLite database (auto-created)
├── backend/
│   ├── main.py             # FastAPI application
│   ├── models.py           # Pydantic models & SQLite schema
│   ├── ingestion/
│   │   ├── parsers.py      # PDF, DOCX, OCR, URL parsers
│   │   └── extractor.py    # LLM extraction via Ollama
│   ├── storage/
│   │   ├── database.py     # SQLite CRUD operations
│   │   └── vector_store.py # Chroma vector embeddings
│   ├── graph/
│   │   └── knowledge_graph.py  # NetworkX graph engine
│   └── query/
│       └── rag_engine.py   # RAG query pipeline
├── frontend/
│   └── app.py              # Streamlit UI (4 tabs)
└── sample_docs/
    └── README.md           # Instructions for sample documents
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/ingest` | Upload file or provide URL |
| GET | `/documents` | List all documents |
| GET | `/documents/{id}` | Get single document |
| GET | `/graph` | Get graph data (nodes + edges) |
| GET | `/graph/export` | Get interactive pyvis HTML |
| POST | `/query` | RAG natural language query |
| GET | `/timeline` | Documents sorted by date |

---

## Configuration

Edit `backend/main.py` to change:
- `OLLAMA_MODEL` — switch between llama3.1:8b and qwen2.5:7b
- `EMBED_MODEL` — switch embedding model
- `DB_PATH` — SQLite database location
- `CHROMA_PATH` — Chroma persistence directory
