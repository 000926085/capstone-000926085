@echo off
start "Backend" /d "%~dp0backend" cmd /k "uvicorn routes:app --reload"
start "Frontend" /d "%~dp0frontend" cmd /k "npm run dev"