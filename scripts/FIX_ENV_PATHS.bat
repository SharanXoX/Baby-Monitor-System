@echo off
echo ==========================================
echo    Environment Path Fixer
echo ==========================================
echo.
echo This script will attempt to refresh your virtual environments
echo to match their new location.
echo.
cd /d "%~dp0"

if exist "ML\tfjs_env" (
    echo [1/2] Refreshing ML\tfjs_env...
    python -m venv "ML\tfjs_env"
)

if exist "Baby_Monitor_App\ML\convert_env" (
    echo [2/2] Refreshing Baby_Monitor_App\ML\convert_env...
    python -m venv "Baby_Monitor_App\ML\convert_env"
)

echo.
echo Environment refresh complete.
pause
