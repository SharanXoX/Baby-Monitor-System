# TensorFlow.js Conversion Guide

## Problem Statement
The trained CNN model (`model.h5`) requires conversion to TensorFlow.js format for browser-based Edge AI deployment. However, the current development environment (Python 3.12 + TensorFlow 2.16+) is incompatible with the `tensorflowjs` converter tool due to the removal of legacy `tf.compat.v1.estimator` APIs.

## Academic Justification
TensorFlow.js conversion requires legacy TensorFlow computational graph APIs that are no longer supported in Python 3.12 / TensorFlow 2.16+. Therefore, conversion is performed in a controlled, backward-compatible environment to preserve model correctness and reproducibility. This safeguards the integrity of the trained weights during the serialization process.

## Conversion Procedure (Workaround)

Follow these steps to convert the model in a compatible isolated environment.

### 1. Create a Compatible Environment
Use **Python 3.9** or **Python 3.10**.

```bash
# Create a virtual environment named 'tfjs_env'
python3.10 -m venv tfjs_env

# Activate the environment
# Windows:
tfjs_env\Scripts\activate
# Mac/Linux:
source tfjs_env/bin/activate
```

### 2. Install Dependencies
Install specific versions of TensorFlow that retain the necessary legacy APIs.

```bash
pip install tensorflow==2.13.0
pip install tensorflowjs
```

### 3. Run Conversion
Execute the conversion command pointing to the trained Keras model.

```bash
# Navigate to the project root
cd Baby_Monitor_App

# Run Converter
tensorflowjs_converter \
  --input_format=keras \
  ML/models/model.h5 \
  ML/models/tfjs_model/
```

### 4. Verification Checklist
After conversion, ensure the directory `ML/models/tfjs_model/` contains:

- [ ] `model.json` (The model topology and configuration)
- [ ] `group1-shard1of*.bin` (Binary weight files)

**Validation Criteria:**
1.  **No Warnings**: Errors regarding `estimator` or `numpy` types should not appear.
2.  **Size Check**: Total size should be approximately equal to the `.h5` file size (~8-10 MB).
3.  **Loading**: The model is ready to be loaded in JavaScript via `tf.loadLayersModel('model.json')`.
