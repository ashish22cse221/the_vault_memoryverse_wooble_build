"""
Entry point for running the MemoryVerse AI backend.
Run as: python run_backend.py
This ensures sys.path includes the project root so all imports resolve.
"""
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        reload_dirs=[os.path.join(os.path.dirname(__file__), "backend")],
    )
