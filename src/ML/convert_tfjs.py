
import numpy as np
import os
import sys

# 1. Monkey patch for numpy 1.24+ compatibility
try:
    np.object = object
    np.bool = bool
    np.int = int
    np.float = float
except AttributeError:
    pass

import tensorflow as tf

# 2. Patch Estimator
try:
    import tensorflow_estimator
    if not hasattr(tf.compat.v1, 'estimator'):
        print("Explicitly patching tf.compat.v1.estimator with tensorflow_estimator module...")
        tf.compat.v1.estimator = tensorflow_estimator
except ImportError:
    print("tensorflow_estimator not found. Installing it is recommended.")
    # Fallback dummy
    if not hasattr(tf.compat.v1, 'estimator'):
        class Dummy: pass
        tf.compat.v1.estimator = Dummy()

from tensorflow.keras.models import load_model
import tensorflowjs as tfjs
from pathlib import Path

BASE_DIR = Path(os.getcwd())
MODEL_H5_PATH = BASE_DIR / "ML/models/model.h5"
OUTPUT_DIR = BASE_DIR / "static/models/baby_model"

def main():
    print(f"Loading Keras model from {MODEL_H5_PATH}...")
    model = load_model(MODEL_H5_PATH)
    
    print(f"Converting to TensorFlow.js format...")
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        
    try:
        tfjs.converters.save_keras_model(model, OUTPUT_DIR)
        print("Conversion Complete.")
        
        files = os.listdir(OUTPUT_DIR)
        print(f"Output files: {files}")
        total_size = sum(os.path.getsize(OUTPUT_DIR / f) for f in files)
        print(f"Total Size: {total_size / (1024*1024):.2f} MB")
        
    except Exception as e:
        print(f"Conversion ERROR: {e}")

if __name__ == "__main__":
    main()
