# ==========================================
#   Baby Monitor App - Project Packager
#   Run this from: Desktop\baby\
# ==========================================

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "===========================================" -ForegroundColor Cyan
Write-Host "   Baby Monitor App - Project Packager    " -ForegroundColor Cyan
Write-Host "===========================================" -ForegroundColor Cyan
Write-Host ""

$ProjectRoot = "C:\Users\Sharan\OneDrive\Desktop\baby"
$OutputZip   = "$env:USERPROFILE\Desktop\BabyMonitorApp_Shareable.zip"
$TempDir     = "$env:TEMP\BabyMonitorPackage"

# Dirs/patterns to EXCLUDE from packaging
$ExcludeDirNames = @(
    '__pycache__',
    'convert_env',   # ML conversion venv (auto-created by SETUP)
    'tfjs_env',      # tfjs venv (not needed at runtime)
    'venv',
    '.venv',
    'env',
    '.git',
    '.agent',
    '.gemini'
)

# ---- Helpers ----------------------------------------

function Should-Exclude($path) {
    foreach ($name in $ExcludeDirNames) {
        if ($path -match "(\\|/)$([regex]::Escape($name))(\\|/|$)") { return $true }
    }
    return $false
}

function Copy-Filtered($Source, $Dest) {
    if (-not (Test-Path $Source)) { return }
    New-Item -ItemType Directory -Path $Dest -Force | Out-Null

    Get-ChildItem -Path $Source -Force | ForEach-Object {
        $target = Join-Path $Dest $_.Name
        if ($_.PSIsContainer) {
            if ($ExcludeDirNames -notcontains $_.Name) {
                Copy-Filtered $_.FullName $target
            } else {
                Write-Host "    [SKIP] $($_.FullName)" -ForegroundColor DarkGray
            }
        } else {
            Copy-Item $_.FullName $target -Force
        }
    }
}

# ---- Clean temp ---------
if (Test-Path $TempDir) { Remove-Item $TempDir -Recurse -Force }
New-Item -ItemType Directory -Path $TempDir | Out-Null

# ---- Step 1: Copy Baby_Monitor_App --------------------
Write-Host "[1/5] Copying Baby_Monitor_App (code, models, datasets)..." -ForegroundColor Green
Copy-Filtered "$ProjectRoot\Baby_Monitor_App" "$TempDir\Baby_Monitor_App"
Write-Host "      Done." -ForegroundColor Gray

# ---- Step 2: Copy static/models -----------------------
Write-Host "[2/5] Copying static/models (TF.js model files)..." -ForegroundColor Green
if (Test-Path "$ProjectRoot\static") {
    Copy-Filtered "$ProjectRoot\static" "$TempDir\static"
    Write-Host "      Done." -ForegroundColor Gray
} else {
    Write-Host "      (skipped - not found)" -ForegroundColor DarkGray
}

# ---- Step 3: Write SETUP.bat --------------------------
Write-Host "[3/5] Creating SETUP.bat and START_APP.bat..." -ForegroundColor Green

$SetupBat = @'
@echo off
setlocal
echo.
echo ==========================================
echo    Baby Monitor App - First-Time Setup
echo ==========================================
echo.
echo Requirements: Python 3.10+  (python.org)
echo.

cd /d "%~dp0"
cd Baby_Monitor_App

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found in PATH.
    echo Please install Python 3.10+ and rerun this script.
    pause
    exit /b 1
)

echo [1/2] Creating virtual environment...
python -m venv venv
if errorlevel 1 ( echo ERROR creating venv. & pause & exit /b 1 )

echo [2/2] Installing dependencies (may take 3-5 min)...
call venv\Scripts\activate.bat
pip install --upgrade pip --quiet
pip install -r requirements.txt
if errorlevel 1 ( echo ERROR installing requirements. & pause & exit /b 1 )

echo.
echo ==========================================
echo    SETUP COMPLETE!
echo    Now run START_APP.bat to launch.
echo ==========================================
echo.
pause
'@

# Write SETUP.bat
$SetupBat | Out-File -FilePath "$TempDir\SETUP.bat" -Encoding ASCII

$StartBat = @'
@echo off
echo.
echo ==========================================
echo    Baby Monitor App - Starting...
echo ==========================================
echo.

cd /d "%~dp0"
cd Baby_Monitor_App

if not exist venv\Scripts\activate.bat (
    echo Virtual environment not found!
    echo Please run SETUP.bat first.
    pause
    exit /b 1
)

call venv\Scripts\activate.bat

echo Server starting on port 5000...
echo.
echo Open your browser to:
echo   Baby Unit   --^>  http://localhost:5000
echo   Parent Unit --^>  http://localhost:5000/monitor
echo.
echo Press Ctrl+C to stop.
echo.
python -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload
pause
'@

$StartBat | Out-File -FilePath "$TempDir\START_APP.bat" -Encoding ASCII

Write-Host "      Done." -ForegroundColor Gray

# ---- Step 4: Write README.md --------------------------
$ReadmeDate = Get-Date -Format "yyyy-MM-dd"
$ReadmeMd = @"
# Baby Monitor AI - Shareable Package
Packaged: $ReadmeDate

## Quick Start

### Prerequisites
- **Python 3.10+** — https://www.python.org/downloads/
  - During install, check **"Add Python to PATH"**
- **Windows 10 or 11**

---

## Setup (Run Once)

1. Extract this ZIP anywhere on your computer
2. Double-click **``SETUP.bat``**
   - Creates a virtual environment and installs all packages
   - Takes ~5 minutes the first time

## Run the App

Double-click **``START_APP.bat``** then open:

| Role | URL |
|------|-----|
| Baby Unit (camera) | http://localhost:5000 |
| Parent Unit (monitor) | http://localhost:5000/monitor |

---

## Configure Alerts

Edit ``Baby_Monitor_App\.env``:

```.env
SMTP_EMAIL=your_gmail@gmail.com
SMTP_PASSWORD=xxxx xxxx xxxx xxxx    # 16-char Gmail App Password
ALERT_RECIPIENT_EMAIL=where_to_send@gmail.com
```

**Gmail App Password setup:**
1. Google Account → Security → 2-Step Verification (enable)
2. Then go to App passwords → Generate for "Mail"

---

## Project Structure

``
BabyMonitorApp_Shareable/
├── SETUP.bat              ← Run first
├── START_APP.bat          ← Run to start
├── README.md              ← This file
├── Baby_Monitor_App/
│   ├── main.py            ← FastAPI server
│   ├── requirements.txt   ← Python packages
│   ├── .env               ← Email/SMS config
│   ├── alerts.db          ← Alert history
│   ├── ML/
│   │   ├── models/        ← Trained AI models (.h5 .keras .tflite tfjs)
│   │   ├── dataset/       ← Training images (baby / not_baby)
│   │   └── scripts/       ← ML training scripts
│   ├── templates/         ← HTML pages
│   └── static/            ← JS, CSS, TF.js
└── static/
    └── models/            ← TF.js model for browser inference
``

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| *python not found* | Install Python 3.10+ with "Add to PATH" |
| *Port 5000 in use* | Edit START_APP.bat, change port |
| *Camera denied* | Allow camera in browser settings |
| *No email alerts* | Check .env credentials |
| *Model not loading* | Ensure static/models/baby_model/ files present |

---

## Tech Stack
- **Backend**: Python 3.10, FastAPI, Uvicorn, WebSockets
- **ML**: TensorFlow/Keras, MobileNetV2, TF.js (BlazeFace)
- **Datasets**: UTKFace, IMDB-WIKI (included)
- **DB**: SQLite (alerts.db)
- **Alerts**: Email via SMTP, SMS via Twilio
"@

$ReadmeMd | Out-File -FilePath "$TempDir\README.md" -Encoding UTF8
Write-Host "[4/5] README.md created." -ForegroundColor Green

# ---- Step 5: Create ZIP --------------------------------
Write-Host "[5/5] Creating ZIP archive..." -ForegroundColor Green
Write-Host "      Destination: $OutputZip" -ForegroundColor Gray

if (Test-Path $OutputZip) { Remove-Item $OutputZip -Force }

# Use Compress-Archive (built-in PowerShell)
Compress-Archive -Path "$TempDir\*" -DestinationPath $OutputZip -CompressionLevel Optimal

Write-Host "      Cleaning temp files..." -ForegroundColor Gray
Remove-Item $TempDir -Recurse -Force

$ZipSizeMB = [math]::Round((Get-Item $OutputZip).Length / 1MB, 1)

Write-Host ""
Write-Host "===========================================" -ForegroundColor Cyan
Write-Host "   PACKAGING COMPLETE!" -ForegroundColor Cyan
Write-Host "===========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  ZIP file: $OutputZip" -ForegroundColor Green
Write-Host "  Size:     $ZipSizeMB MB" -ForegroundColor Green
Write-Host ""
Write-Host "  Recipient steps:" -ForegroundColor Yellow
Write-Host "    1. Extract zip" -ForegroundColor Yellow
Write-Host "    2. Run SETUP.bat" -ForegroundColor Yellow
Write-Host "    3. Run START_APP.bat" -ForegroundColor Yellow
Write-Host ""
