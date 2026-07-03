# Sample Documents

Place sample personal documents in this folder to test MemoryVerse AI.

## Recommended document types

| Type | Examples |
|------|---------|
| **Certifications** | AWS Certified Developer, Google Cloud cert PDFs, Coursera completion certificates |
| **Internship Letters** | Offer letters, completion letters, recommendation letters |
| **Project Reports** | Final year project PDF, hackathon project descriptions |
| **Resumes / CVs** | Your current resume in PDF or DOCX format |
| **Academic Documents** | Transcripts, mark sheets, degree certificates |
| **Awards** | Achievement certificates, competition results |

## Supported formats

- **PDF** (`.pdf`) — best quality, preserves formatting
- **DOCX** (`.docx`) — Microsoft Word documents
- **Images** (`.png`, `.jpg`, `.jpeg`, `.tiff`) — uses OCR (requires Tesseract installed)

## How to test

1. Copy a few sample documents into this folder
2. Start the backend: `uvicorn backend.main:app --reload --port 8000` (from project root)
3. Start the frontend: `streamlit run frontend/app.py` (from project root)
4. Use the **Upload** tab to upload each document
5. Watch the Knowledge Graph build connections between your documents!

## OCR tip

For image-based documents (scanned certificates), ensure Tesseract is installed:
- **Windows**: Download from https://github.com/UB-Mannheim/tesseract/wiki
- **macOS**: `brew install tesseract`
- **Linux**: `sudo apt-get install tesseract-ocr`

## Privacy note

All processing is done **locally** — documents never leave your machine.
The LLM runs via Ollama on your local hardware.
