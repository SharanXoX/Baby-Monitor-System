import os
import subprocess

SAVED_MODEL_DIR = os.path.join("ML", "models", "saved_model")
OUTPUT_DIR = os.path.join("static", "models", "baby_model")

if not os.path.exists(SAVED_MODEL_DIR):
    print(f"Error: {SAVED_MODEL_DIR} does not exist")
    exit(1)

if os.path.exists(OUTPUT_DIR):
    import shutil
    shutil.rmtree(OUTPUT_DIR)

os.makedirs(OUTPUT_DIR, exist_ok=True)

print(f"Converting {SAVED_MODEL_DIR} to TensorFlow.js at {OUTPUT_DIR}...")

# Use pip to install tensorflowjs if needed
try:
    import tensorflowjs
except ImportError:
    print("Installing tensorflowjs...")
    subprocess.run(["pip", "install", "tensorflowjs"], check=True)
    import tensorflowjs

# Convert using Python API
import tensorflowjs.converters as converters
converters.convert_tf_saved_model(
    SAVED_MODEL_DIR,
    OUTPUT_DIR
)

print(f"\n✅ SUCCESS: Model converted to {OUTPUT_DIR}")
print(f"   Verify: {os.path.exists(os.path.join(OUTPUT_DIR, 'model.json'))}")
