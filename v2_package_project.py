import os
import zipfile
from pathlib import Path
from datetime import datetime

# Configuration
PROJECT_ROOT = Path(r"C:\Users\Sharan\OneDrive\Desktop\baby")
# Save the zip one level up from the project root
OUTPUT_ZIP = PROJECT_ROOT.parent / "BabyMonitorApp_Full_Project.zip"

# Items to strictly EXCLUDE (metadata and temporary files)
STRICT_EXCLUDE = {
    ".git",
    ".agent",
    ".gemini",
    "__pycache__",
    ".ipynb_checkpoints",
    "BabyMonitorApp_Full_Project.zip",
    "BabyMonitorApp_Shareable.zip",
}

def get_fix_env_bat():
    """
    Script to help fix virtual environments if they are broken after unzipping
    due to absolute path differences.
    """
    return (
        "@echo off\r\n"
        "echo ==========================================\r\n"
        "echo    Environment Path Fixer\r\n"
        "echo ==========================================\r\n"
        "echo.\r\n"
        "echo This script will attempt to refresh your virtual environments\r\n"
        "echo to match their new location.\r\n"
        "echo.\r\n"
        "cd /d \"%~dp0\"\r\n"
        "\r\n"
        "if exist \"ML\\tfjs_env\" (\r\n"
        "    echo [1/2] Refreshing ML\\tfjs_env...\r\n"
        "    python -m venv \"ML\\tfjs_env\"\r\n"
        ")\r\n"
        "\r\n"
        "if exist \"Baby_Monitor_App\\ML\\convert_env\" (\r\n"
        "    echo [2/2] Refreshing Baby_Monitor_App\\ML\\convert_env...\r\n"
        "    python -m venv \"Baby_Monitor_App\\ML\\convert_env\"\r\n"
        ")\r\n"
        "\r\n"
        "echo.\r\n"
        "echo Environment refresh complete.\r\n"
        "pause\r\n"
    )

def get_start_bat():
    return (
        "@echo off\r\n"
        "cd /d \"%~dp0\"\r\n"
        "echo Starting Baby Monitor App...\r\n"
        "cd Baby_Monitor_App\r\n"
        "\r\n"
        ":: Check if a main venv exists, if not, offer to create it\r\n"
        "if not exist venv (\r\n"
        "    echo No main virtual environment found.\r\n"
        "    echo Creating one now (this may take a few minutes)...\r\n"
        "    python -m venv venv\r\n"
        "    call venv\\Scripts\\activate.bat\r\n"
        "    pip install -r requirements.txt\r\n"
        ") else (\r\n"
        "    call venv\\Scripts\\activate.bat\r\n"
        ")\r\n"
        "\r\n"
        "echo Server is starting...\r\n"
        "python -m uvicorn main:app --host 0.0.0.0 --port 5000\r\n"
        "pause\r\n"
    )

def main():
    print("===========================================")
    print("   Full Project Packager (Inc. Environments)")
    print("===========================================")
    print(f"Project Root: {PROJECT_ROOT}")
    print(f"Output Zip:   {OUTPUT_ZIP}")
    print()

    if OUTPUT_ZIP.exists():
        print(f"Removing existing zip...")
        OUTPUT_ZIP.unlink()

    file_count = 0
    
    # We use ZipFile with allowZip64=True because 1.7GB + datasets might exceed 2GB/4GB limits
    with zipfile.ZipFile(OUTPUT_ZIP, 'w', compression=zipfile.ZIP_DEFLATED, allowZip64=True) as zf:
        
        # Add a helper BAT files at root level of ZIP
        print("Adding utility BAT files...")
        zf.writestr("FIX_ENV_PATHS.bat", get_fix_env_bat())
        zf.writestr("START_SERVER.bat", get_start_bat())

        # Traverse and add everything
        print("Scanning and adding files (this may take several minutes)...")
        for file_path in PROJECT_ROOT.rglob("*"):
            if not file_path.is_file():
                continue
            
            # Check exclusions
            rel_path = file_path.relative_to(PROJECT_ROOT)
            if any(part in STRICT_EXCLUDE for part in rel_path.parts):
                continue
            
            # Arc name in zip
            arc_name = str(rel_path).replace("\\", "/") # Ensure forward slashes for zip compatibility
            
            try:
                zf.write(file_path, arc_name)
                file_count += 1
                if file_count % 1000 == 0:
                    print(f"   {file_count:,} files added...")
            except Exception as e:
                print(f"   [ERROR] Could not add {arc_name}: {e}")

    print()
    print("===========================================")
    print("   PACKAGING FINISHED")
    print("===========================================")
    size_gb = OUTPUT_ZIP.stat().st_size / (1024**3)
    print(f"Total files: {file_count:,}")
    print(f"Zip size:    {size_gb:.2f} GB")
    print(f"Location:    {OUTPUT_ZIP}")

if __name__ == "__main__":
    main()
