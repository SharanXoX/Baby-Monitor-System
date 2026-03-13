
import numpy as np
import os
import shutil

# Monkey patch for numpy 1.24+ compatibility
try:
    np.object = object
    np.bool = bool
    np.int = int
    np.float = float
except AttributeError:
    pass

import tensorflow as tf
from tensorflow.keras.models import load_model
import tensorflowjs as tfjs
from pathlib import Path

BASE_DIR = Path(os.getcwd())
MODEL_H5_PATH = BASE_DIR / "ML/models/model.h5"
TEMP_SAVED_MODEL = BASE_DIR / "ML/models/temp_saved_model"
OUTPUT_DIR = BASE_DIR / "ML/models/tfjs_model"

def main():
    print(f"Loading Keras model from {MODEL_H5_PATH}...")
    model = load_model(MODEL_H5_PATH)
    
    print(f"Saving to temporary SavedModel format at {TEMP_SAVED_MODEL}...")
    # Clean temp dir
    if os.path.exists(TEMP_SAVED_MODEL):
        shutil.rmtree(TEMP_SAVED_MODEL)
    model.save(TEMP_SAVED_MODEL, save_format='tf')
    
    print(f"Converting SavedModel to TensorFlow.js format...")
    # Clean output dir
    if os.path.exists(OUTPUT_DIR):
        shutil.rmtree(OUTPUT_DIR)
    os.makedirs(OUTPUT_DIR)
        
    try:
        # Use the specific converter for saved_model
        tfjs.converters.convert_tf_saved_model(str(TEMP_SAVED_MODEL), str(OUTPUT_DIR))
        print("Conversion Complete.")
        
        # Verify files
        files = os.listdir(OUTPUT_DIR)
        print(f"Output files: {files}")
        
        # Check size
        total_size = sum(os.path.getsize(OUTPUT_DIR / f) for f in files)
        print(f"Total Size: {total_size / (1024*1024):.2f} MB")
        
    except Exception as e:
        print(f"Conversion Failed: {e}")
    finally:
        # Cleanup temp
        if os.path.exists(TEMP_SAVED_MODEL):
            shutil.rmtree(TEMP_SAVED_MODEL)

if __name__ == "__main__":
    main()
