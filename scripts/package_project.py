"""
Baby Monitor App - Project Packager
Packages the project into a shareable zip, excluding virtual environments.
Run from anywhere - paths are hardcoded.
"""

import os
import sys
import zipfile
from pathlib import Path
from datetime import datetime

# ── Configuration ──────────────────────────────────────────────────
PROJECT_ROOT = Path(r"C:\Users\Sharan\OneDrive\Desktop\baby")
OUTPUT_ZIP   = PROJECT_ROOT.parent / "BabyMonitorApp_Shareable.zip"

# Directories to EXCLUDE
EXCLUDE_DIRS = {
    "__pycache__",
    "convert_env",
    "tfjs_env",
    "venv",
    ".venv",
    "env",
    ".git",
    ".agent",
    ".gemini",
    "_package_temp",
}

# Roots to include (relative to PROJECT_ROOT)
INCLUDE_ROOTS = [
    "Baby_Monitor_App",
    "static",
]

def should_exclude(rel_path: Path) -> bool:
    return any(part in EXCLUDE_DIRS for part in rel_path.parts)

def get_setup_bat():
    lines = [
        "@echo off",
        "setlocal",
        "echo.",
        "echo ==========================================",
        "echo    Baby Monitor App - First-Time Setup",
        "echo ==========================================",
        "echo.",
        "echo Requires Python 3.10+  (python.org)",
        "echo.",
        "",
        "cd /d \"%~dp0\"",
        "cd Baby_Monitor_App",
        "",
        "python --version >nul 2>&1",
        "if errorlevel 1 (",
        "    echo ERROR: Python not found. Install Python 3.10+ with Add to PATH checked.",
        "    pause",
        "    exit /b 1",
        ")",
        "",
        "echo [1/2] Creating virtual environment...",
        "python -m venv venv",
        "if errorlevel 1 ( echo ERROR creating venv. & pause & exit /b 1 )",
        "",
        "echo [2/2] Installing packages (3-5 minutes)...",
        "call venv\\Scripts\\activate.bat",
        "python -m pip install --upgrade pip --quiet",
        "pip install -r requirements.txt",
        "if errorlevel 1 ( echo ERROR installing requirements. & pause & exit /b 1 )",
        "",
        "echo.",
        "echo ==========================================",
        "echo    SETUP COMPLETE! Run START_APP.bat next.",
        "echo ==========================================",
        "echo.",
        "pause",
    ]
    return "\r\n".join(lines)

def get_start_bat():
    lines = [
        "@echo off",
        "echo.",
        "echo ==========================================",
        "echo    Baby Monitor App - Starting...",
        "echo ==========================================",
        "echo.",
        "",
        "cd /d \"%~dp0\"",
        "cd Baby_Monitor_App",
        "",
        "if not exist venv\\Scripts\\activate.bat (",
        "    echo Virtual environment not found. Run SETUP.bat first.",
        "    pause",
        "    exit /b 1",
        ")",
        "",
        "call venv\\Scripts\\activate.bat",
        "",
        "echo Server is starting on port 5000...",
        "echo.",
        "echo Open browser:",
        "echo   Baby Unit   --^>  http://localhost:5000",
        "echo   Parent Unit --^>  http://localhost:5000/monitor",
        "echo.",
        "echo Press Ctrl+C to stop the server.",
        "echo.",
        "python -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload",
        "pause",
    ]
    return "\r\n".join(lines)

def get_readme():
    date_str = datetime.now().strftime('%Y-%m-%d')
    lines = [
        "# Baby Monitor AI - Shareable Package",
        f"Packaged: {date_str}",
        "",
        "## Quick Start",
        "",
        "### Prerequisites",
        "- **Python 3.10+** - https://www.python.org/downloads/",
        "  - Check 'Add Python to PATH' during installation",
        "- Windows 10 / 11",
        "",
        "---",
        "",
        "## First-Time Setup",
        "",
        "1. Extract this ZIP to any folder on your PC",
        "2. Double-click **SETUP.bat**",
        "   - Creates a Python venv and installs all packages (~5 min)",
        "",
        "## Run the App",
        "",
        "Double-click **START_APP.bat**, then open:",
        "",
        "| Role | URL |",
        "|------|-----|",
        "| Baby Unit (camera side) | http://localhost:5000 |",
        "| Parent Unit (monitor)   | http://localhost:5000/monitor |",
        "",
        "---",
        "",
        "## Configure Email Alerts",
        "",
        "Edit `Baby_Monitor_App\\.env`:",
        "",
        "```",
        "SMTP_EMAIL=your_gmail@gmail.com",
        "SMTP_PASSWORD=xxxx xxxx xxxx xxxx   # 16-char Gmail App Password",
        "ALERT_RECIPIENT_EMAIL=alert_target@gmail.com",
        "```",
        "",
        "**Get Gmail App Password:**",
        "Google Account > Security > 2-Step Verification > App passwords > Generate",
        "",
        "---",
        "",
        "## Project Structure",
        "",
        "```",
        "BabyMonitorApp/",
        "├── SETUP.bat               <- Run first (creates venv)",
        "├── START_APP.bat           <- Run to launch the server",
        "├── README.md               <- This file",
        "├── Baby_Monitor_App/",
        "│   ├── main.py             <- FastAPI server entry point",
        "│   ├── requirements.txt    <- Python dependencies",
        "│   ├── .env                <- Config: email/SMS credentials",
        "│   ├── alerts.db           <- SQLite alert history",
        "│   ├── ML/",
        "│   │   ├── models/         <- AI models (.h5 .keras .tflite + TF.js)",
        "│   │   ├── dataset/        <- Training images (baby / not_baby)",
        "│   │   └── scripts/        <- Training & conversion scripts",
        "│   ├── templates/          <- HTML pages",
        "│   └── static/             <- JavaScript, CSS",
        "└── static/",
        "    └── models/             <- TF.js models for browser inference",
        "```",
        "",
        "---",
        "",
        "## Troubleshooting",
        "",
        "| Problem | Fix |",
        "|---------|-----|",
        "| python not found | Install Python 3.10+ with 'Add to PATH' |",
        "| Port 5000 in use | Edit START_APP.bat, change 5000 to another port |",
        "| Camera blocked | Allow camera permission in browser |",
        "| No email alerts | Check .env credentials; use Gmail App Password |",
        "",
        "---",
        "",
        "## Tech Stack",
        "- Backend: Python 3.10, FastAPI, Uvicorn, WebSockets, SQLite",
        "- AI/ML: TensorFlow/Keras, MobileNetV2, TensorFlow.js, BlazeFace",
        "- Datasets: UTKFace, IMDB-WIKI (included in package)",
        "- Alerts: SMTP Email + Twilio SMS",
    ]
    return "\n".join(lines)

def main():
    print()
    print("===========================================")
    print("   Baby Monitor App - Project Packager    ")
    print("===========================================")
    print()

    if OUTPUT_ZIP.exists():
        print(f"Removing existing zip: {OUTPUT_ZIP}")
        OUTPUT_ZIP.unlink()

    print(f"Output: {OUTPUT_ZIP}")
    print()

    done = 0
    skipped = 0

    with zipfile.ZipFile(OUTPUT_ZIP, 'w', compression=zipfile.ZIP_DEFLATED,
                         allowZip64=True, compresslevel=6) as zf:

        # ── Generated files ────────────────────────────────────────
        print("[1/4] Adding SETUP.bat ...")
        zf.writestr("SETUP.bat", get_setup_bat())

        print("[2/4] Adding START_APP.bat ...")
        zf.writestr("START_APP.bat", get_start_bat())

        print("[3/4] Adding README.md ...")
        zf.writestr("README.md", get_readme())

        # ── Project files ──────────────────────────────────────────
        print("[4/4] Adding project files...")
        print("      (This will take several minutes due to dataset size)")
        print()

        for root_name in INCLUDE_ROOTS:
            root_path = PROJECT_ROOT / root_name
            if not root_path.exists():
                print(f"      [SKIP] {root_name} - directory not found")
                continue

            print(f"      Processing: {root_name}/")

            for file_path in root_path.rglob("*"):
                if not file_path.is_file():
                    continue

                try:
                    rel = file_path.relative_to(PROJECT_ROOT)
                except ValueError:
                    continue

                if should_exclude(rel):
                    skipped += 1
                    continue

                arc_name = "/".join(rel.parts)  # use forward slashes in zip

                try:
                    zf.write(str(file_path), arc_name)
                    done += 1
                    if done % 1000 == 0:
                        print(f"      {done:,} files added so far...", flush=True)
                except OSError as e:
                    print(f"      [WARN] Could not add {arc_name}: {e}")
                    skipped += 1
                except Exception as e:
                    print(f"      [WARN] Unexpected error for {arc_name}: {e}")
                    skipped += 1

    size_mb = OUTPUT_ZIP.stat().st_size / (1024 * 1024)

    print()
    print("===========================================")
    print("   PACKAGING COMPLETE!")
    print("===========================================")
    print()
    print(f"  ZIP:     {OUTPUT_ZIP}")
    print(f"  Size:    {size_mb:.1f} MB")
    print(f"  Files:   {done:,} added, {skipped:,} skipped")
    print()
    print("  Recipient steps:")
    print("    1. Extract zip to any folder")
    print("    2. Run SETUP.bat  (first time only)")
    print("    3. Run START_APP.bat")
    print()

if __name__ == "__main__":
    main()
