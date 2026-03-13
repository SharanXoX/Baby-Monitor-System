
import tensorflow as tf
import numpy as np
import io
from PIL import Image

# Global model variable
model = None
OPTIMAL_THRESHOLD = 0.35
MARGIN = 0.05

def init_model(model_path):
    global model
    try:
        print(f"Loading Baby Classifier from {model_path}...")
        model = tf.keras.models.load_model(model_path)
        print("✅ Backend baby classifier loaded successfully")
    except Exception as e:
        print(f"❌ Failed to load backend model: {e}")

def predict_baby(image_bytes):
    global model
    if model is None:
        return {"babyStatus": "MODEL_LOADING", "confidence": 0}

    try:
        # Load image from bytes
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        image_np = np.array(image)

        # Preprocess
        image_tensor = tf.image.resize(image_np, (224, 224))
        image_tensor = tf.keras.applications.mobilenet_v2.preprocess_input(image_tensor)
        image_tensor = tf.expand_dims(image_tensor, axis=0)

        # Predict
        prediction = model.predict(image_tensor, verbose=0)[0][0]


        # 🔥 STEP 5: ADD CONFIDENCE MARGIN RULE (IMPORTANT)
        # Prevent borderline predictions.
        # If score is too close to threshold -> classify as NOT BABY.
        if prediction < OPTIMAL_THRESHOLD and abs(prediction - OPTIMAL_THRESHOLD) > MARGIN:
            is_baby = True
        else:
            is_baby = False
            
        confidence = float(abs(1 - prediction) if is_baby else prediction)

        return {
            "type": "vision_update",
            "babyStatus": "BABY" if is_baby else "NOT BABY",
            "confidence": round(confidence * 100, 2),
            "babyDetected": bool(is_baby) # Helper for backend logic
        }
    except Exception as e:
        print(f"Inference Error: {e}")
        return {"babyStatus": "ERROR", "confidence": 0}
