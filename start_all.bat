@echo off
setlocal
set "ROOT=%~dp0"

echo [EduAgent] Starting backend and frontend in separate windows...
start "EduAgent Backend" cmd /k call "%ROOT%start_backend.bat"
start "EduAgent Frontend" cmd /k call "%ROOT%start_frontend.bat"

echo.
echo [EduAgent] When both services are ready, open:
echo http://localhost:5173
echo.
pause
endlocal

