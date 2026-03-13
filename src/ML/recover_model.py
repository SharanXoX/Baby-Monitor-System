
import tensorflow as tf
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.layers import Dense, GlobalAveragePooling2D, Dropout, Input, BatchNormalization
from tensorflow.keras.models import Model
import os
import shutil

H5_PATH = os.path.join("ML", "models", "model.h5")
SAVED_MODEL_DIR = os.path.join("ML", "models", "saved_model")
IMG_SIZE = (224, 224)

def recover():
    print("Rebuilding model architecture...")
    # Base Model: MobileNetV2
    base_model = MobileNetV2(
        weights='imagenet',
        include_top=False,
        input_shape=(IMG_SIZE[0], IMG_SIZE[1], 3)
    )

    # Custom Head (Match train_improved.py exactly!)
    x = base_model.output
    x = GlobalAveragePooling2D()(x)
    x = BatchNormalization()(x)
    x = Dropout(0.5)(x)
    output = Dense(1, activation='sigmoid')(x)

    model = Model(inputs=base_model.input, outputs=output)
    
    print(f"Loading weights from {H5_PATH}...")
    try:
        model.load_weights(H5_PATH)
        print("Weights loaded successfully.")
    except Exception as e:
        print(f"Failed to load weights: {e}")
        # Try loading with by_name=True if strict fails
        try:
            print("Retrying with by_name=True...")
            model.load_weights(H5_PATH, by_name=True)
            print("Weights loaded (by_name).")
        except Exception as e2:
            print(f"Failed again: {e2}")
            exit(1)

    if os.path.exists(SAVED_MODEL_DIR):
        try:
            shutil.rmtree(SAVED_MODEL_DIR)
        except:
            pass
            
    print(f"Exporting to SavedModel at {SAVED_MODEL_DIR}...")
    tf.saved_model.save(model, SAVED_MODEL_DIR)
    print("Export complete.")

if __name__ == "__main__":
    if not os.path.exists("ML"):
        os.chdir("../..")
    recover()
