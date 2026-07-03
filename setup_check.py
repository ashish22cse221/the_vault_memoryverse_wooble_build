"""
MemoryVerse AI — Pre-flight environment checker.
Called by start_memoryverse.bat before launching the app.
Exits with code 1 on critical errors, 0 otherwise.
"""
import sys
import os
import subprocess
import importlib

ROOT = os.path.dirname(os.path.abspath(__file__))
ERRORS = []
WARNINGS = []
SEP = "-" * 56


def ok(label):
    print(f"    [OK]   {label}")


def err(label, detail=""):
    msg = f"{label}: {detail}" if detail else label
    print(f"    [FAIL] {msg}")
    ERRORS.append(label)


def warn(label, detail=""):
    msg = f"{label}: {detail}" if detail else label
    print(f"    [WARN] {msg}")
    WARNINGS.append(label)


# ── 1. Python version ────────────────────────────────────────
print(f"\n{SEP}")
print("  MemoryVerse AI — Pre-flight Checks")
print(SEP)

print("\n  [1] Python version")
v = sys.version_info
if v >= (3, 10):
    ok(f"Python {v.major}.{v.minor}.{v.micro}")
else:
    err(f"Python {v.major}.{v.minor}", "3.10+ required")

# ── 2. Required packages ─────────────────────────────────────
print("\n  [2] Python packages")

PKGS = [
    ("fastapi",              "fastapi"),
    ("uvicorn",              "uvicorn"),
    ("streamlit",            "streamlit"),
    ("PyMuPDF (fitz)",       "fitz"),
    ("python-docx",          "docx"),
    ("pytesseract",          "pytesseract"),
    ("Pillow",               "PIL"),
    ("requests",             "requests"),
    ("beautifulsoup4",       "bs4"),
    ("sentence-transformers","sentence_transformers"),
    ("chromadb",             "chromadb"),
    ("networkx",             "networkx"),
    ("pyvis",                "pyvis"),
    ("plotly",               "plotly"),
    ("pydantic",             "pydantic"),
    ("ollama",               "ollama"),
    ("httpx",                "httpx"),
]

for display, mod in PKGS:
    try:
        importlib.import_module(mod)
        ok(display)
    except ImportError as e:
        err(display, str(e))

# ── 3. Tesseract binary ───────────────────────────────────────
print("\n  [3] Tesseract OCR binary (optional — needed for image files)")
try:
    result = subprocess.run(
        ["tesseract", "--version"],
        capture_output=True, text=True, timeout=5
    )
    if result.returncode == 0:
        version_line = result.stdout.splitlines()[0] if result.stdout else result.stderr.splitlines()[0]
        ok(f"tesseract found — {version_line.strip()}")
    else:
        warn("tesseract", "binary not found — image OCR will be unavailable")
except FileNotFoundError:
    warn("tesseract", "not in PATH — image OCR will be unavailable")
except Exception as e:
    warn("tesseract", str(e))

# ── 4. Ollama service ─────────────────────────────────────────
print("\n  [4] Ollama service")
OLLAMA_EXE = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama.exe")
if not os.path.exists(OLLAMA_EXE):
    err("Ollama", f"binary not found at {OLLAMA_EXE} — install from https://ollama.ai")
else:
    ok(f"Ollama binary found at {OLLAMA_EXE}")
    try:
        import urllib.request
        urllib.request.urlopen("http://localhost:11434", timeout=3)
        ok("Ollama API reachable at localhost:11434")
    except Exception as e:
        warn("Ollama service", "not running — the launcher will start it automatically")

# ── 5. Data directories ───────────────────────────────────────
print("\n  [5] Data directories")
for rel in ["data", "data/originals", "data/chroma"]:
    path = os.path.join(ROOT, rel.replace("/", os.sep))
    os.makedirs(path, exist_ok=True)
    if os.path.isdir(path):
        ok(path)
    else:
        err(rel, "could not create directory")

# ── Summary ───────────────────────────────────────────────────
print(f"\n{SEP}")
if ERRORS:
    print(f"  RESULT: {len(ERRORS)} critical error(s) — fix before running.\n")
    for e in ERRORS:
        print(f"    ✗ {e}")
    print()
    sys.exit(1)
elif WARNINGS:
    print(f"  RESULT: Ready (with {len(WARNINGS)} warning(s) — some features may be limited).\n")
    for w in WARNINGS:
        print(f"    ! {w}")
    print()
    sys.exit(0)
else:
    print("  RESULT: All checks passed — ready to launch!\n")
    sys.exit(0)
