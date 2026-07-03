@echo off
setlocal enabledelayedexpansion
title MemoryVerse AI — Setup ^& Launcher

REM =========================================================
REM  MemoryVerse AI — One-Click Setup & Launch
REM  Steps:
REM    1. Check Python
REM    2. Create venv  (once)
REM    3. Install packages  (once)
REM    4. Create data directories
REM    5. Start Ollama service (auto)
REM    6. Run pre-flight checks
REM    7. Launch backend  (port 8000)
REM    8. Launch frontend (port 8501)
REM    9. Open browser
REM =========================================================

set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"

set "VENV=%ROOT%\venv"
set "PYTHON=%VENV%\Scripts\python.exe"
set "REQS=%ROOT%\requirements.txt"
set "STAMP=%VENV%\.install_done"
set "OLLAMA_EXE=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
set "OLLAMA_MODEL=qwen2.5:0.5b"

cls
echo.
echo  =====================================================
echo    M e m o r y V e r s e   A I
echo    AI-Powered Digital Identity System
echo  =====================================================
echo.

REM ---------------------------------------------------------
REM  STEP 1 — Python
REM ---------------------------------------------------------
echo  [1/7]  Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo  ERROR: Python not found. Install from https://www.python.org/
    pause & exit /b 1
)
for /f "tokens=2 delims= " %%V in ('python --version 2^>^&1') do set "PYVER=%%V"
echo         Python %PYVER% found.
echo.

REM ---------------------------------------------------------
REM  STEP 2 — Virtual environment
REM ---------------------------------------------------------
echo  [2/7]  Virtual environment...
if not exist "%PYTHON%" (
    echo         Creating venv...
    python -m venv "%VENV%"
    if errorlevel 1 ( echo  ERROR: venv creation failed. & pause & exit /b 1 )
    echo         Created: %VENV%
) else (
    echo         Already exists.
)
echo.

REM ---------------------------------------------------------
REM  STEP 3 — Python packages
REM ---------------------------------------------------------
echo  [3/7]  Python packages...
if not exist "%STAMP%" (
    echo         Installing — this takes 5-10 mins on first run...
    echo.
    "%PYTHON%" -m pip install -r "%REQS%" --disable-pip-version-check --no-cache-dir --no-warn-script-location 2>&1
    REM Verify core packages actually imported (ignore pip exit code quirks)
    "%PYTHON%" -c "import fastapi,streamlit,chromadb,networkx,sentence_transformers" >nul 2>&1
    if errorlevel 1 (
        echo  ERROR: Package install failed. Run manually:
        echo    "%PYTHON%" -m pip install -r "%REQS%"
        pause & exit /b 1
    )
    echo installed > "%STAMP%"
    echo         Packages installed successfully.
) else (
    echo         Already installed ^(delete venv\ to reinstall^).
)
echo.

REM ---------------------------------------------------------
REM  STEP 4 — Data directories
REM ---------------------------------------------------------
echo  [4/7]  Data directories...
if not exist "%ROOT%\data"              mkdir "%ROOT%\data"
if not exist "%ROOT%\data\originals"    mkdir "%ROOT%\data\originals"
if not exist "%ROOT%\data\chroma"       mkdir "%ROOT%\data\chroma"
if not exist "%ROOT%\data\hf_cache"    mkdir "%ROOT%\data\hf_cache"
echo         Ready.
echo.

REM Set env vars so models download into project folder (not lost on disk cleanup)
set "HF_HOME=%ROOT%\data\hf_cache"
set "SENTENCE_TRANSFORMERS_HOME=%ROOT%\data\hf_cache"

REM ---------------------------------------------------------
REM  STEP 5 — Ollama service
REM ---------------------------------------------------------
echo  [5/7]  Ollama service...
if not exist "%OLLAMA_EXE%" (
    echo  ERROR: Ollama not found at %OLLAMA_EXE%
    echo  Install from https://ollama.ai then re-run this script.
    pause & exit /b 1
)

REM Check if Ollama is already running
"%PYTHON%" -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:11434',timeout=2)" >nul 2>&1
if errorlevel 1 (
    echo         Starting Ollama service...
    start "" /B "%OLLAMA_EXE%" serve
    REM Wait up to 20s for it to come up
    set /a "OLL_TRIES=0"
    :WAIT_OLLAMA
        timeout /t 2 /nobreak >nul
        "%PYTHON%" -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:11434',timeout=2)" >nul 2>&1
        if not errorlevel 1 goto OLLAMA_UP
        set /a "OLL_TRIES+=1"
        if !OLL_TRIES! GTR 10 (
            echo  WARNING: Ollama service did not respond. Continuing anyway...
            goto OLLAMA_DONE
        )
        goto WAIT_OLLAMA
    :OLLAMA_UP
    echo         Ollama service is running.
) else (
    echo         Ollama already running.
)

REM Check if the model is available
:OLLAMA_DONE
"%PYTHON%" -c "import urllib.request,json; r=urllib.request.urlopen('http://127.0.0.1:11434/api/tags',timeout=3); models=[m['name'] for m in json.loads(r.read())['models']]; print('FOUND' if any('%OLLAMA_MODEL%' in m for m in models) else 'MISSING')" 2>nul | findstr "FOUND" >nul 2>&1
if errorlevel 1 (
    echo         Model '%OLLAMA_MODEL%' not found locally. Pulling now ~400MB...
    "%OLLAMA_EXE%" pull %OLLAMA_MODEL% 2>&1
) else (
    echo         Model '%OLLAMA_MODEL%' is ready.
)
echo.

REM ---------------------------------------------------------
REM  STEP 6 — Pre-flight checks
REM ---------------------------------------------------------
echo  [6/7]  Pre-flight checks...
echo.
"%PYTHON%" "%ROOT%\setup_check.py"
set "CHECK=!errorlevel!"
echo.
if "!CHECK!"=="1" (
    echo  Some critical checks failed. See above.
    echo  Fix the errors then re-run this script.
    pause & exit /b 1
)

REM ---------------------------------------------------------
REM  STEP 7 — Launch
REM ---------------------------------------------------------
echo  [7/7]  Launching services...

REM Clear ports 8000 / 8501
for /f "tokens=5" %%P in ('netstat -ano 2^>nul ^| findstr /R ":8000 .*LISTENING"') do taskkill /PID %%P /F >nul 2>&1
for /f "tokens=5" %%P in ('netstat -ano 2^>nul ^| findstr /R ":8501 .*LISTENING"') do taskkill /PID %%P /F >nul 2>&1
timeout /t 1 /nobreak >nul

echo         Starting backend  (http://localhost:8000)...
start "MemoryVerse - Backend" cmd /k "title MemoryVerse Backend && set HF_HOME=%ROOT%\data\hf_cache && set SENTENCE_TRANSFORMERS_HOME=%ROOT%\data\hf_cache && cd /d "%ROOT%" && "%PYTHON%" run_backend.py"

echo         Waiting for backend...
set /a "TRIES=0"
:WAIT_BACKEND
    "%PYTHON%" -c "import urllib.request,sys; urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=2); sys.exit(0)" >nul 2>&1
    if not errorlevel 1 goto BACKEND_UP
    set /a "TRIES+=1"
    if !TRIES! GTR 30 (
        echo  WARNING: Backend timed out. Check the Backend window for errors.
        goto BACKEND_UP
    )
    timeout /t 3 /nobreak >nul
    goto WAIT_BACKEND

:BACKEND_UP
echo         Backend ready!

echo         Starting frontend (http://localhost:8501)...
start "MemoryVerse - Frontend" cmd /k "title MemoryVerse Frontend && set HF_HOME=%ROOT%\data\hf_cache && set SENTENCE_TRANSFORMERS_HOME=%ROOT%\data\hf_cache && cd /d "%ROOT%" && "%PYTHON%" run_frontend.py"

timeout /t 6 /nobreak >nul
start "" "http://localhost:8501"

echo.
echo  =====================================================
echo   MemoryVerse AI is running!
echo.
echo   Frontend  :  http://localhost:8501
echo   Backend   :  http://localhost:8000
echo   API Docs  :  http://localhost:8000/docs
echo.
echo   Close the Backend + Frontend windows to stop.
echo  =====================================================
echo.
pause
