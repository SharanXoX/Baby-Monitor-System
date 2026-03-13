"""
Baby Monitor App - Project Packager (No Dataset)
Packages the project into a shareable zip, EXCLUDING datasets.
"""

import os
import sys
import zipfile
from pathlib import Path
from datetime import datetime

# ── Configuration ──────────────────────────────────────────────────
PROJECT_ROOT = Path(r"C:\Users\Sharan\OneDrive\Desktop\baby")
APP_DIR = PROJECT_ROOT / "Baby_Monitor_App"
OUTPUT_ZIP = PROJECT_ROOT / "BabyMonitorApp_Shareable_v2.zip"

# Directories to EXCLUDE (mostly datasets and environments)
EXCLUDE_DIRS = {
    "__pycache__",
    "venv",
    ".venv",
    "env",
    ".git",
    ".agent",
    ".gemini",
    "convert_env",
    "tfjs_env",
    "dataset",      # Training images
    "data",         # Raw/Processed datasets
    "evaluation",    # Evaluation logs/images if large
    "node_modules",
}

# Specific files to exclude
EXCLUDE_FILES = {
    "package_project.py",
    "package_no_dataset.py",
    "v2_package_project.py",
    "package_for_sharing.py",
    "test.zip",
    "alerts.db", # Exclude local alert history
    ".env",      # Exclude local credentials
}

def get_setup_bat():
    return r"""@echo off
setlocal
echo.
echo ==========================================
echo    Baby Monitor App - First-Time Setup
echo ==========================================
echo.
echo Requires Python 3.10+  (python.org)
echo.

cd /d "%~dp0"
cd Baby_Monitor_App

python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found. Install Python 3.10+ with "Add to PATH" checked.
    pause
    exit /b 1
)

echo [1/2] Creating virtual environment...
python -m venv venv
if errorlevel 1 ( echo ERROR creating venv. & pause & exit /b 1 )

echo [2/2] Installing packages (3-5 minutes)...
call venv\Scripts\activate.bat
python -m pip install --upgrade pip --quiet
pip install -r requirements.txt
if errorlevel 1 ( echo ERROR installing requirements. & pause & exit /b 1 )

if not exist .env (
    echo [INFO] Creating .env from .env.example
    copy .env.example .env
)

echo.
echo ==========================================
echo    SETUP COMPLETE! Run START_APP.bat next.
echo ==========================================
echo.
pause
"""

def get_start_bat():
    return r"""@echo off
echo.
echo ==========================================
echo    Baby Monitor App - Starting...
echo ==========================================
echo.

cd /d "%~dp0"
cd Baby_Monitor_App

if not exist venv\Scripts\activate.bat (
    echo Virtual environment not found. Run SETUP.bat first.
    pause
    exit /b 1
)

call venv\Scripts\activate.bat

echo Server is starting on port 8080...
echo.
echo Open browser:
echo   Main Dashboard --^>  http://localhost:8080
echo   Baby Unit      --^>  http://localhost:8080/camera
echo   Parent Unit    --^>  http://localhost:8080/monitor
echo.
echo Press Ctrl+C to stop the server.
echo.

python main.py
pause
"""

def get_readme():
    date_str = datetime.now().strftime('%Y-%m-%d')
    return f"""# Baby Monitor AI - Shareable Package

Packaged: {date_str}

This package contains the full source code for the Baby Monitor App. 
**Note:** Large datasets have been excluded to keep the file size small. Pre-trained AI models ARE included.

## Quick Start (on a new laptop)

1. **Extract** this ZIP to a folder.
2. **Run SETUP.bat** (requires Python 3.10+ installed).
   - This creates a virtual environment and installs dependencies.
3. **Run START_APP.bat**.
4. Access the app:
   - Dashboard: http://localhost:8080
   - Baby Unit (Camera): http://localhost:8080/camera
   - Parent Unit (Monitor): http://localhost:8080/monitor

---

## How to add your own dataset
If you want to use the training scripts provided in `ML/scripts/`:
1. Create the directory: `Baby_Monitor_App/ML/dataset/`
2. Create two subfolders inside: `baby` and `not_baby`.
3. Paste your training images into these folders.
4. The training scripts will now automatically find the data.

---

## Configuration
Edit `Baby_Monitor_App/.env` to configure:
- SMTP Email credentials for alerts.
- Twilio credentials for SMS alerts.
- PARENT_EMAIL and PARENT_PHONE for recipient settings.

## Folder Structure
- `Baby_Monitor_App/`: Core application code.
- `Baby_Monitor_App/main.py`: Main entry point (FastAPI).
- `Baby_Monitor_App/ML/models/`: Pre-trained models (included).
- `Baby_Monitor_App/ML/scripts/`: Training and conversion tools.
- `Baby_Monitor_App/static/`: Frontend assets (JS, CSS).
- `Baby_Monitor_App/templates/`: HTML templates.
"""

def main():
    print(f"Creating ZIP: {OUTPUT_ZIP}")
    
    if OUTPUT_ZIP.exists():
        OUTPUT_ZIP.unlink()
        
    with zipfile.ZipFile(OUTPUT_ZIP, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        # 1. Add generated batch files and README
        zf.writestr("SETUP.bat", get_setup_bat())
        zf.writestr("START_APP.bat", get_start_bat())
        zf.writestr("README.md", get_readme())

        # 2. Add Baby_Monitor_App files
        added_count = 0
        skipped_count = 0
        
        roots_to_process = [APP_DIR]
        root_static = PROJECT_ROOT / "static"
        if root_static.exists():
            roots_to_process.append(root_static)

        for root in roots_to_process:
            for file in root.rglob("*"):
                if file.is_file():
                    # Check exclusions
                    rel_parts = file.relative_to(PROJECT_ROOT).parts
                    
                    if any(part in EXCLUDE_DIRS for part in rel_parts):
                        skipped_count += 1
                        continue
                    
                    if file.name in EXCLUDE_FILES:
                        skipped_count += 1
                        continue
                        
                    # Standardizing path for ZIP (forward slashes)
                    arcname = "/".join(file.relative_to(PROJECT_ROOT).parts)
                    
                    try:
                        zf.write(file, arcname)
                        added_count += 1
                        if added_count % 100 == 0:
                            print(f"Added {added_count} files...")
                    except Exception as e:
                        print(f"Error adding {file}: {e}")

    print(f"\\nPackaging Complete!")
    print(f"Output: {OUTPUT_ZIP}")
    print(f"Added {added_count} files, skipped {skipped_count} files.")
    print(f"Final ZIP size: {OUTPUT_ZIP.stat().st_size / 1024 / 1024:.2f} MB")

if __name__ == "__main__":
    main()
