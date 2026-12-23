@echo off
rem Starts the CV scorer for n8n. Keep this window open while job track runs.
cd /d "%~dp0"
venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8765
pause
