@echo off
start "Backend" /d "%~dp0backend" cmd /k uvicorn routes:app --reload

echo Waiting for backend to start...
:wait_loop
curl -s http://127.0.0.1:8000 >nul
if %errorlevel% neq 0 (
    timeout /t 1 /nobreak >nul
    goto wait_loop
)

echo Starting frontend...
start "Frontend" /d "%~dp0frontend" cmd /k npm run dev