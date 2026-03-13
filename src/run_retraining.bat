@echo off
cd /d "%~dp0"
echo ===========================================
echo  Starting Full Model Improvements + Conversion
echo ===========================================

echo [1/3] Training Improved Model (Approx 30-45 mins)...
echo NOTE: Using class weights, heavy fine-tuning (top 50 layers), improved head.
python ML\scripts\train_improved.py
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Training failed!
    pause
    exit /b %ERRORLEVEL%
)

echo [2/3] Converting to TensorFlow.js...
call ML\scripts\finish_conversion.bat
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Conversion failed!
    pause
    exit /b %ERRORLEVEL%
)

echo [3/3] Restarting Server...
python main.py
