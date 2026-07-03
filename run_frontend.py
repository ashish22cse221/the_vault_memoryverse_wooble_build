"""
Entry point for running the MemoryVerse AI Streamlit frontend.
Run as: python run_frontend.py
"""
import sys
import os
import subprocess

# Add project root to path so backend imports work if needed
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

frontend_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend", "app.py")

subprocess.run([
    sys.executable, "-m", "streamlit", "run",
    frontend_path,
    "--server.port", "8501",
    "--server.headless", "false",
    "--server.fileWatcherType", "none",
], check=True)
