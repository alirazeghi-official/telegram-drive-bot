@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: .venv was not found.
    echo Run run_bot.bat once to create it.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -c "import requests, dotenv, telegram; print('OK: dependencies are installed'); print('telegram version:', telegram.__version__)"
pause
