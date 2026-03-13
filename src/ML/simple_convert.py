
import os
import sys
import numpy as np

# PATCH
try:
    np.object = object
    np.bool = bool
    np.int = int
    np.float = float
    np.typeDict = np.sctypeDict
except AttributeError:
    pass

import tensorflow as tf
from tensorflow.keras.models import load_model, Model
import tensorflowjs as tfjs

# PATCH: Ensure tf.compat.v1.estimator exists
try:
    from tensorflow.python.estimator import estimator_lib
    tf.compat.v1.estimator = estimator_lib
except ImportError:
    pass
except AttributeError:
    pass

def main():
    print("Starting Simple Conversion...")
    base_dir = os.getcwd()
    model_path = os.path.join(base_dir, "ML", "models", "model.h5")
    output_dir = os.path.join(base_dir, "static", "models", "baby_model")
    
    if not os.path.exists(model_path):
        print(f"Model not found: {model_path}")
        return
        
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    print(f"Loading model from {model_path}...")
    model = load_model(model_path)
    
    print(f"Saving to {output_dir}...")
    try:
        tfjs.converters.save_keras_model(model, output_dir)
        print("TFJS MODEL SAVED SUCCESSFULLY")
    except Exception as e:
        print(f"Conversion failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
