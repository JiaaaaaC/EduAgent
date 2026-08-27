@echo off
setlocal
set "ROOT=%~dp0"
pushd "%ROOT%backend"

if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" --version >nul 2>nul
  if errorlevel 1 (
    echo [EduAgent] Existing .venv is broken. Recreating it...
    rmdir /s /q ".venv"
  )
)

if not exist ".venv\Scripts\python.exe" (
  echo [EduAgent] Creating Python virtual environment...
  python -m venv .venv
  if errorlevel 1 (
    echo [EduAgent] Failed to create .venv. Please install Python 3.10+ and add it to PATH.
    pause
    exit /b 1
  )
)

call ".venv\Scripts\activate.bat"

python -c "import fastapi, uvicorn, httpx, anyio, docx, pypdf, pptx, reportlab" >nul 2>nul
if errorlevel 1 (
  echo [EduAgent] Installing backend dependencies...
  python -m pip install -r requirements.txt
  if errorlevel 1 (
    echo [EduAgent] Failed to install backend dependencies.
    pause
    exit /b 1
  )
)
if not errorlevel 1 (
  echo [EduAgent] Backend dependencies are ready.
)

echo [EduAgent] Starting FastAPI backend at http://127.0.0.1:8000
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

popd
endlocal
