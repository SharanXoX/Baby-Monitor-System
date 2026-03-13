@echo off
cd /d "%~dp0"
echo Starting Baby Monitor App...
cd Baby_Monitor_App

:: Check if a main venv exists, if not, offer to create it
if not exist venv (
    echo No main virtual environment found.
    echo Creating one now (this may take a few minutes)...
    python -m venv venv
    call venv\Scripts\activate.bat
    pip install -r requirements.txt
) else (
    call venv\Scripts\activate.bat
)

echo Server is starting...
python -m uvicorn main:app --host 0.0.0.0 --port 5000
pause
