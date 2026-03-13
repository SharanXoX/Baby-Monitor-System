
import tensorflow as tf
import os
import shutil

H5_PATH = os.path.join("ML", "models", "model.h5")
SAVED_MODEL_DIR = os.path.join("ML", "models", "saved_model")

def export():
    if not os.path.exists(H5_PATH):
        print(f"Error: {H5_PATH} does not exist.")
        exit(1)
        
    print(f"Loading model from {H5_PATH}...")
    try:
        # Load with compile=False to avoid custom metric issues
        model = tf.keras.models.load_model(H5_PATH, compile=False)
        print("Model loaded successfully.")
    except Exception as e:
        print(f"Failed to load model: {e}")
        exit(1)

    if os.path.exists(SAVED_MODEL_DIR):
        shutil.rmtree(SAVED_MODEL_DIR)
        
    print(f"Exporting to SavedModel at {SAVED_MODEL_DIR}...")
    # Using tf.saved_model.save is robust
    tf.saved_model.save(model, SAVED_MODEL_DIR)
    print("Export complete.")

if __name__ == "__main__":
    if not os.path.exists("ML"):
        # Handle running from scripts folder
        os.chdir("../..")
    export()
