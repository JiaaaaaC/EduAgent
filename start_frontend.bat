@echo off
setlocal
set "ROOT=%~dp0"
pushd "%ROOT%frontend"

if not exist "node_modules" (
  where pnpm >nul 2>nul
  if not errorlevel 1 (
    echo [EduAgent] Installing frontend dependencies with pnpm...
    call pnpm install
  ) else (
    echo [EduAgent] pnpm not found. Installing frontend dependencies with npm...
    call npm install
  )
  if errorlevel 1 (
    echo [EduAgent] Failed to install frontend dependencies. Please install Node.js 18+.
    pause
    exit /b 1
  )
)

where pnpm >nul 2>nul
if not errorlevel 1 (
  echo [EduAgent] Starting Vue frontend with pnpm at http://localhost:5173
  call pnpm dev
) else (
  echo [EduAgent] pnpm not found. Starting Vue frontend with npm at http://localhost:5173
  call npm run dev
)

popd
endlocal

