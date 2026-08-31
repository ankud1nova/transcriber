@echo off
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" "transcriber.py"
) else if exist ".venv-win\Scripts\python.exe" (
    ".venv-win\Scripts\python.exe" "transcriber.py"
) else (
    py "transcriber.py"
)

pause
