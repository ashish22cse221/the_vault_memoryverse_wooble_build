@echo off
setlocal EnableExtensions EnableDelayedExpansion
title MemoryVerse AI - One Click Launcher
color 0D

set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"
set "VENV=%ROOT%\.memoryverse_venv"
set "PYTHON=%VENV%\Scripts\python.exe"
set "STAMP=%VENV%\.memoryverse_requirements_v2"

cls
echo.
echo   =========================================================
echo        MEMORYVERSE AI  -  YOUR STORY, UNDERSTOOD
echo   =========================================================
echo.

set "PY_LAUNCHER="
python --version >nul 2>&1
if not errorlevel 1 set "PY_LAUNCHER=python"
if not defined PY_LAUNCHER (
    py -3 --version >nul 2>&1
    if not errorlevel 1 set "PY_LAUNCHER=py -3"
)
if not defined PY_LAUNCHER (
    echo   [ERROR] Python 3.10 or newer is required.
    echo   Install it from https://python.org and run this file again.
    pause
    exit /b 1
)

set "NEED_VENV=0"
if not exist "%PYTHON%" set "NEED_VENV=1"
if exist "%PYTHON%" (
    "%PYTHON%" --version >nul 2>&1
    if errorlevel 1 set "NEED_VENV=1"
)

if "%NEED_VENV%"=="1" (
    echo   [1/5] Creating a private Python environment...
    if exist "%VENV%" rmdir /s /q "%VENV%"
    %PY_LAUNCHER% -m venv "%VENV%"
    if errorlevel 1 goto :failed
) else (
    echo   [1/5] Python environment ready.
)

if not exist "%STAMP%" (
    echo   [2/5] Installing application components - first launch may take a few minutes...
    "%PYTHON%" -m pip install -r "%ROOT%\requirements.txt" --disable-pip-version-check
    if errorlevel 1 goto :failed
    echo ready>"%STAMP%"
) else (
    echo   [2/5] Application components ready.
)

if not exist "%ROOT%\data" mkdir "%ROOT%\data"
if not exist "%ROOT%\data\originals" mkdir "%ROOT%\data\originals"
if not exist "%ROOT%\data\chroma" mkdir "%ROOT%\data\chroma"
echo   [3/5] Private local vault ready.

for /f "tokens=5" %%P in ('netstat -ano 2^>nul ^| findstr /R ":8000 .*LISTENING"') do taskkill /PID %%P /F >nul 2>&1
for /f "tokens=5" %%P in ('netstat -ano 2^>nul ^| findstr /R ":8501 .*LISTENING"') do taskkill /PID %%P /F >nul 2>&1

echo   [4/5] Starting intelligence engine...
start "MemoryVerse Intelligence Engine" /min "%PYTHON%" "%ROOT%\run_backend.py"

set /a TRIES=0
:wait_backend
"%PYTHON%" -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=2)" >nul 2>&1
if not errorlevel 1 goto :backend_ready
set /a TRIES+=1
if !TRIES! GEQ 40 (
    echo   [ERROR] Intelligence engine did not start. Check its window.
    pause
    exit /b 1
)
timeout /t 2 /nobreak >nul
goto :wait_backend

:backend_ready
echo   [5/5] Opening your identity cockpit...
start "MemoryVerse Interface" /min "%PYTHON%" "%ROOT%\run_frontend.py"
timeout /t 4 /nobreak >nul
start "" "http://127.0.0.1:8501"

echo.
echo   MemoryVerse is running.
echo   App:      http://127.0.0.1:8501
echo   API:      http://127.0.0.1:8000/docs
echo.
echo   You may close this launcher. Close the two MemoryVerse windows to stop.
echo   =========================================================
pause
exit /b 0

:failed
echo.
echo   [ERROR] Setup could not be completed.
echo   Check your internet connection and the message above, then try again.
pause
exit /b 1
