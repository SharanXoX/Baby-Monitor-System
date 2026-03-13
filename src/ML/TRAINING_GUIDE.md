# 🧠 Baby Monitor AI Training Pipeline

This guide explains how to train the robust baby detection model using MobileNetV2 with correct preprocessing and a two-phase training strategy.

## 🚀 1. Architecture Overview

- **Model**: MobileNetV2 (ImageNet weights, no top layers)
- **Input Shape**: (224, 224, 3)
- **Preprocessing**: `tf.keras.applications.mobilenet_v2.preprocess_input` (Scales to [-1, 1])
- **Classifier Head**: GlobalAveragePooling2D → Dropout(0.4) → Dense(1, 'sigmoid')

## 📂 2. Dataset Setup
Before training, you must populate the dataset directories:

1.  Place **2000+ baby images** in:
    `ML/dataset/baby/`
2.  Place **2000+ not-baby images** (adults, empty rooms, pets) in:
    `ML/dataset/not_baby/`

Ensure images are diverse (different lighting, angles, distances).

## ⚙️ 3. Training Process (Two-Phase Strategy)

The script `ML/scripts/train_improved.py` executes:

### Phase 1: Transfer Learning (Frozen Base)
- **Goal**: Train only the new classifier head.
- **Base Model**: Frozen (weights not updated).
- **Epochs**: 8
- **Learning Rate**: 1e-3 (High)
- **Result**: Initializes the head without destroying pre-trained weights.

### Phase 2: Fine-Tuning (Unfrozen Top Layers)
- **Goal**: Adapt the top layers to specific baby features.
- **Base Model**: Unfrozen top 20 layers.
- **Epochs**: 10
- **Learning Rate**: 1e-5 (Low)
- **Callbacks**: EarlyStopping, ReduceLROnPlateau.
- **Result**: High accuracy (>92%) and robustness.

## 🏃‍♂️ 4. Running Training

Execute the script from the project root:

```bash
python ML/scripts/train_improved.py
```

### Expected Output:
```text
🔄 Preparing Data Generators...
✅ Class Indices: {'baby': 0, 'not_baby': 1}
🚀 Starting Phase 1...
Epoch 1/8 - loss: 0.35 - accuracy: 0.85
...
🔓 Starting Phase 2...
Epoch 1/10 - loss: 0.15 - accuracy: 0.94
...
📊 Evaluating Final Model...
✅ Final Accuracy: 94.5%
✅ Confusion Matrix:
[[380  20]
 [ 15 385]]
💾 Model saved to ML/models/model.h5
📦 Converting to TensorFlow.js...
✅ TFJS model saved to static/models/baby_model
```

## 🛠️ 5. Post-Training Conversion (If automatic fails)

If the script fails to convert automatically (due to dependency issues), use the external converter:

```bash
# Option 1: Using the provided fix script
python convert_super_fix.py

# Option 2: Using tensorflowjs directly
tensorflowjs_converter --input_format=keras ML/models/model.h5 static/models/baby_model
```

## 🔍 Debugging
- **Dataset missing**: Ensure `ML/dataset` is not empty.
- **Memory OOM**: Reduce `BATCH_SIZE` in `train_improved.py` (e.g., to 16).
- **No Convergence**: Check learning rate or dataset quality.

---
**Note**: Do not modify `DATA_DIR` path unless you move the dataset. The script expects `ML/dataset`.
