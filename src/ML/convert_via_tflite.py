
import numpy as np
import os
import shutil
import subprocess
import sys

# Monkey patch for numpy (just in case)
try:
    np.object = object
    np.bool = bool
    np.int = int
    np.float = float
except AttributeError:
    pass

import tensorflow as tf
from tensorflow.keras.models import load_model
from pathlib import Path

BASE_DIR = Path(os.getcwd())
MODEL_H5_PATH = BASE_DIR / "ML/models/model.h5"
TFLITE_PATH = BASE_DIR / "ML/models/model.tflite"
OUTPUT_DIR = BASE_DIR / "ML/models/tfjs_model"

def main():
    print(f"Loading Keras model from {MODEL_H5_PATH}...")
    model = load_model(MODEL_H5_PATH)
    
    print("Converting to TFLite...")
    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    tflite_model = converter.convert()
    
    with open(TFLITE_PATH, "wb") as f:
        f.write(tflite_model)
    print(f"TFLite model saved to {TFLITE_PATH}")
    
    print("Converting TFLite to TensorFlow.js (via subprocess to isolate)...")
    
    # We use subprocess to call tensorflowjs_converter
    # BUT we need to ensure the subprocess doesn't crash on numpy.
    # We can't easily patch the subprocess unless we change the site-packages.
    # HOWEVER, we can try to run it from python directly.
    
    # Try importing here
    try:
        import tensorflowjs as tfjs
        # Check if we can invoke the main entry point or a function
        # tfjs.converters.convert(['--input_format=tf_lite', ...])
        # Looking at library, tfjs.converters seems to have `convert` that takes args?
        # Or `tfjs.converters.tf_saved_model_conversion_v2.convert_tf_saved_model`
        # There isn't a clear public API for TFLite in `tensorflowjs.converters`?
        
        # Actually, let's look at `tensorflowjs_converter` command usage:
        # tensorflowjs_converter --input_format=tf_lite --output_format=tfjs_graph_model input output
        
        # If I run this as a subprocess, it might hit the numpy error again.
        # OPTION: Use `python -c "import numpy; numpy.object=object; from tensorflowjs.converters import converter; converter.pip_main()"`?
        # That's a clever way to patch it.
        
        cmd = [
            sys.executable, "-c",
            "import numpy; numpy.object=object; numpy.bool=bool; numpy.int=int; numpy.float=float; "
            "from tensorflowjs.converters import converter; "
            "import sys; "
            "sys.argv = ['tensorflowjs_converter', '--input_format=tf_lite', '--output_format=tfjs_graph_model', "
            f"'{str(TFLITE_PATH).replace(os.sep, '/')}', '{str(OUTPUT_DIR).replace(os.sep, '/')}']; "
            "converter.pip_main()"
        ]
        
        # Clean output
        if os.path.exists(OUTPUT_DIR):
            shutil.rmtree(OUTPUT_DIR)
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        print("STDOUT:", result.stdout)
        print("STDERR:", result.stderr)
        
        if result.returncode == 0:
            print("Conversion SUCCESS via TFLite!")
            files = os.listdir(OUTPUT_DIR)
            print(f"Output files: {files}")
            total_size = sum(os.path.getsize(OUTPUT_DIR / f) for f in files)
            print(f"Total Size: {total_size / (1024*1024):.2f} MB")
        else:
            print("Conversion FAILED.")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
