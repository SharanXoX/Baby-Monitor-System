@echo off
echo ===========================================
echo  Installing Dependencies & Converting Model
echo ===========================================

cd /d "%~dp0..\.."

if exist "ML\convert_env" rmdir /s /q "ML\convert_env"

echo Creating virtual environment...
python -m venv ML\convert_env

echo Installing TensorFlow.js...
ML\convert_env\Scripts\python -m pip install "tensorflowjs" "numpy<2.0"

echo List of scripts installed:
dir ML\convert_env\Scripts

echo Converting Keras model to TensorFlow.js format...
if not exist "static\models\baby_model" mkdir "static\models\baby_model"
ML\convert_env\Scripts\python -m tensorflowjs.converters.converter --input_format=tf_saved_model ML/models/saved_model static/models/baby_model

echo verifying...
if exist "static\models\baby_model\model.json" (
    echo SUCCESS: Model converted and placed in static/models/baby_model
) else (
    echo ERROR: Conversion failed.
)

echo Cleaning up...
rmdir /s /q ML\convert_env

rem pause
