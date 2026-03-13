"""
Server-side baby recognition using your trained model.h5.
Used when the browser doesn't have the TF.js model (e.g. convert_tfjs not run).
"""
import io
from pathlib import Path

# Lazy-loaded model (loaded on first predict)
_model = None
IMG_SIZE = (224, 224)
MODEL_PATH = Path(__file__).resolve().parent / "ML" / "models" / "model.h5"


def _load_model():
    global _model
    if _model is not None:
        return _model
    try:
        from tensorflow.keras.models import load_model as keras_load_model
        from tensorflow.keras.preprocessing.image import load_img, img_to_array
        import numpy as np
    except ImportError:
        raise RuntimeError("TensorFlow is required. Install with: pip install tensorflow")
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Model not found at {MODEL_PATH}")
    _model = keras_load_model(str(MODEL_PATH))
    return _model


def predict_image(image_bytes: bytes) -> dict:
    """
    Run baby vs not_baby on image bytes.
    Returns {"label": "baby"|"not_baby", "confidence": float, "p_baby": float}.
    """
    from tensorflow.keras.preprocessing.image import load_img, img_to_array
    import numpy as np

    model = _load_model()
    # Load from bytes: save to a buffer and use load_img with target_size
    img = load_img(io.BytesIO(image_bytes), target_size=IMG_SIZE, color_mode="rgb")
    arr = img_to_array(img) / 255.0
    arr = arr.reshape((1,) + arr.shape)
    pred = model.predict(arr, verbose=0)
    p_not_baby = float(pred[0][0])
    p_baby = 1.0 - p_not_baby
    label = "baby" if p_baby >= 0.5 else "not_baby"
    confidence = p_baby if label == "baby" else p_not_baby
    return {"label": label, "confidence": round(confidence, 4), "p_baby": round(p_baby, 4)}
