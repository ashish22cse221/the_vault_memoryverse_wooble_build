"""Small, dependency-safe preflight check for MemoryVerse AI."""
from __future__ import annotations

import importlib
import sys

PACKAGES = {
    "fastapi": "FastAPI", "uvicorn": "Uvicorn", "streamlit": "Streamlit",
    "chromadb": "ChromaDB", "networkx": "NetworkX", "plotly": "Plotly",
    "fitz": "PyMuPDF", "docx": "python-docx",
}

print("MemoryVerse AI - preflight")
failed = False
if sys.version_info < (3, 10):
    print(f"[FAIL] Python {sys.version.split()[0]} (3.10+ required)")
    failed = True
else:
    print(f"[OK] Python {sys.version.split()[0]}")
for module, label in PACKAGES.items():
    try:
        importlib.import_module(module)
        print(f"[OK] {label}")
    except Exception as exc:
        print(f"[FAIL] {label}: {exc}")
        failed = True
print("[OK] Offline AI mode (no Ollama or model download required)")
raise SystemExit(1 if failed else 0)
