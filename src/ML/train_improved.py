
import os
import numpy as np
import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.layers import Dense, GlobalAveragePooling2D, Dropout, Input, BatchNormalization
from tensorflow.keras.models import Model
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau, ModelCheckpoint
from sklearn.metrics import classification_report, confusion_matrix, recall_score
from sklearn.utils import class_weight
import matplotlib.pyplot as plt

# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------
DATA_DIR = os.path.join("ML", "dataset")
MODEL_SAVE_PATH = os.path.join("ML", "models", "model.keras")
IMG_SIZE = (224, 224)
BATCH_SIZE = 32
EPOCHS_PHASE_1 = 3   # Transfer Learning (Frozen base)
EPOCHS_PHASE_2 = 12  # Fine Tuning (Unfrozen top layers)
LEARNING_RATE_1 = 1e-3
LEARNING_RATE_2 = 1e-5

# Ensure directories exist
os.makedirs(os.path.dirname(MODEL_SAVE_PATH), exist_ok=True)

# ---------------------------------------------------------
# 1. DATA PREPARATION & AUGMENTATION
# ---------------------------------------------------------
print("\n🔄 Preparing Data Generators...")

# Correct preprocessing function for MobileNetV2 (scales to [-1, 1])
preprocessing_function = tf.keras.applications.mobilenet_v2.preprocess_input

train_datagen = ImageDataGenerator(
    preprocessing_function=preprocessing_function,
    rotation_range=20,
    width_shift_range=0.15,
    height_shift_range=0.15,
    shear_range=0.15,
    zoom_range=0.2,
    horizontal_flip=True,
    brightness_range=[0.8, 1.2],
    fill_mode='nearest',
    validation_split=0.2  # 20% validation split
)

# Generators
# Assuming structure: ML/dataset/baby/*.jpg, ML/dataset/not_baby/*.jpg
try:
    train_generator = train_datagen.flow_from_directory(
        DATA_DIR,
        target_size=IMG_SIZE,
        batch_size=BATCH_SIZE,
        class_mode='binary',
        subset='training',
        shuffle=True
    )

    validation_generator = train_datagen.flow_from_directory(
        DATA_DIR,
        target_size=IMG_SIZE,
        batch_size=BATCH_SIZE,
        class_mode='binary', # simple binary labels
        subset='validation',
        shuffle=False # Identifying specific images for evaluation
    )
except Exception as e:
    print(f"❌ Error loading dataset from {DATA_DIR}: {e}")
    exit(1)

# Check class balance
class_indices = train_generator.class_indices
print(f"✅ Class Indices: {class_indices}")
print(f"✅ Training Samples: {train_generator.samples}")
# Check class balance
class_indices = train_generator.class_indices
print(f"✅ Class Indices: {class_indices}")
print(f"✅ Training Samples: {train_generator.samples}")
print(f"✅ Validation Samples: {validation_generator.samples}")

# Compute Class Weights
print("\n⚖️ Computing Class Weights...")
class_weights = class_weight.compute_class_weight(
    class_weight='balanced',
    classes=np.unique(train_generator.classes),
    y=train_generator.classes
)
class_weight_dict = dict(enumerate(class_weights))
print(f"✅ Class Weights: {class_weight_dict}")

if train_generator.samples == 0:
    print("❌ No images found! Please populate ML/dataset/baby and ML/dataset/not_baby")
    exit(1)

# ---------------------------------------------------------
# 2. MODEL ARCHITECTURE
# ---------------------------------------------------------
print("\n🏗️ Building Model (MobileNetV2)...")

# Base Model: MobileNetV2 (Imagenet weights, include_top=False)
base_model = MobileNetV2(
    weights='imagenet',
    include_top=False,
    input_shape=(IMG_SIZE[0], IMG_SIZE[1], 3)
)

# Freeze base model initially (Phase 1)
base_model.trainable = False

# Custom Head
x = base_model.output
x = GlobalAveragePooling2D()(x)
x = BatchNormalization()(x)
x = Dropout(0.5)(x)
output = Dense(1, activation='sigmoid')(x)

model = Model(inputs=base_model.input, outputs=output)

# ---------------------------------------------------------
# 3. PHASE 1: TRANSFER LEARNING (Frozen Base)
# ---------------------------------------------------------
print(f"\n🚀 Starting Phase 1: Transfer Learning ({EPOCHS_PHASE_1} epochs, LR={LEARNING_RATE_1})...")

model.compile(
    optimizer=Adam(learning_rate=LEARNING_RATE_1),
    loss='binary_crossentropy',
    metrics=['accuracy', tf.keras.metrics.Precision(name='precision'), tf.keras.metrics.Recall(name='recall'), tf.keras.metrics.AUC(name='auc')]
)

callbacks_phase1 = [
    EarlyStopping(monitor='val_loss', patience=3, restore_best_weights=True, verbose=1)
]

history1 = model.fit(
    train_generator,
    epochs=EPOCHS_PHASE_1,
    validation_data=validation_generator,
    callbacks=callbacks_phase1,
    class_weight=class_weight_dict
)

# ---------------------------------------------------------
# 4. PHASE 2: FINE TUNING (Unfrozen Top Layers)
# ---------------------------------------------------------
print(f"\n🔓 Starting Phase 2: Fine Tuning ({EPOCHS_PHASE_2} epochs, LR={LEARNING_RATE_2})...")

# Unfreeze base model
base_model.trainable = True

# Fine-tune from this layer onwards
# MobileNetV2 has 155 layers total. Unfreeze top 50
fine_tune_at = len(base_model.layers) - 50

# Freeze all the layers before the `fine_tune_at` layer
for layer in base_model.layers[:fine_tune_at]:
    layer.trainable = False

print(f"✅ Unfrozen layers starting from layer {fine_tune_at}")

# Recompile with lower learning rate
model.compile(
    optimizer=Adam(learning_rate=LEARNING_RATE_2), # Low LR for fine-tuning
    loss='binary_crossentropy',
    metrics=['accuracy', tf.keras.metrics.Precision(name='precision'), tf.keras.metrics.Recall(name='recall'), tf.keras.metrics.AUC(name='auc')]
)

callbacks_phase2 = [
    EarlyStopping(monitor='val_loss', patience=3, restore_best_weights=True, verbose=1),
    ReduceLROnPlateau(monitor='val_loss', factor=0.2, patience=2, min_lr=1e-7, verbose=1),
    ModelCheckpoint(MODEL_SAVE_PATH, monitor='val_accuracy', save_best_only=True, verbose=1)
]

history2 = model.fit(
    train_generator,
    epochs=EPOCHS_PHASE_2,
    validation_data=validation_generator,
    callbacks=callbacks_phase2,
    class_weight=class_weight_dict
)

# ---------------------------------------------------------
# 5. EVALUATION
# ---------------------------------------------------------
print("\n📊 Evaluating Final Model...")

# Determine best threshold if needed, but standard is 0.5 for sigmoid
val_loss, val_acc, val_prec, val_rec, val_auc = model.evaluate(validation_generator)
print(f"✅ Final Validation Accuracy: {val_acc*100:.2f}%")
print(f"✅ Final Precision: {val_prec*100:.2f}%")
print(f"✅ Final Recall: {val_rec*100:.2f}%")
print(f"✅ Final AUC: {val_auc:.4f}")
f1_score = 2 * (val_prec * val_rec) / (val_prec + val_rec + 1e-7)
print(f"✅ Final F1-Score: {f1_score*100:.2f}%")

# Confusion Matrix
print("\n📉 Generating Confusion Matrix...")
# Predict on validation set
# Note: validation_generator is reset or shuffled=False to align predictions
validation_generator.reset()
Y_pred = model.predict(validation_generator)
y_pred = (Y_pred > 0.5).astype(int).reshape(-1)
y_true = validation_generator.classes

cm = confusion_matrix(y_true, y_pred)
print("Confusion Matrix:")
print(cm)
print("\nClassification Report:")
target_names = list(validation_generator.class_indices.keys())
print(classification_report(y_true, y_pred, target_names=target_names))

# Print Per-Class Recall specifically
print("\n🔍 Per-Class Recall:")
recalls = recall_score(y_true, y_pred, average=None)
for i, class_name in enumerate(target_names):
    print(f"   - {class_name}: {recalls[i]*100:.2f}%")

# Save Final Model in Keras v3 format
# Save Final Model in Keras v3 format
model.save(MODEL_SAVE_PATH)
print(f"\n💾 Model saved to {MODEL_SAVE_PATH}")

# ALso Save as TensorFlow SavedModel (Best for TFJS conversion)
SAVED_MODEL_DIR = os.path.join("ML", "models", "saved_model")
if os.path.exists(SAVED_MODEL_DIR):
    import shutil
    shutil.rmtree(SAVED_MODEL_DIR)
model.export(SAVED_MODEL_DIR) # Keras 3 standard export
print(f"\n💾 SavedModel exported to {SAVED_MODEL_DIR}")

# ALso Save as TensorFlow SavedModel (Best for TFJS conversion)
SAVED_MODEL_DIR = os.path.join("ML", "models", "saved_model")
if os.path.exists(SAVED_MODEL_DIR):
    import shutil
    shutil.rmtree(SAVED_MODEL_DIR)
model.export(SAVED_MODEL_DIR) # Keras 3 standard export
print(f"\n💾 SavedModel exported to {SAVED_MODEL_DIR}")

# Save metrics to file
with open("final_metrics_v2.txt", "w") as f:
    f.write(f"Final Validation Accuracy: {val_acc*100:.2f}%\n")
    f.write(f"Final Precision: {val_prec*100:.2f}%\n")
    f.write(f"Final Recall: {val_rec*100:.2f}%\n")
    f.write(f"Final AUC: {val_auc:.4f}\n")
    f.write(f"Final F1-Score: {f1_score*100:.2f}%\n")
    f.write("\nConfusion Matrix:\n")
    f.write(str(cm))
    f.write("\n\nClassification Report:\n")
    f.write(classification_report(y_true, y_pred, target_names=target_names))
    f.write("\n\nPer-Class Recall:\n")
    for i, class_name in enumerate(target_names):
        f.write(f"   - {class_name}: {recalls[i]*100:.2f}%\n")
print("\n📄 Metrics saved to final_metrics_v2.txt")

# ---------------------------------------------------------
# 6. CONVERSION TO TFJS
# ---------------------------------------------------------
print("\n📦 Converting to TensorFlow.js...")
output_dir = os.path.join(os.getcwd(), "static", "models", "baby_model")

try:
    import tensorflowjs as tfjs
except ImportError:
    print("❌ tensorflowjs python library not found. Running CLI command...")
    import subprocess
    cmd = [
        "tensorflowjs_converter", 
        "--input_format=keras", 
        "ML/models/model.h5", 
        "static/models/baby_model"
    ]
    subprocess.run(cmd, check=True)
except Exception as e:
    print(f"❌ TFJS Conversion failed via Python API: {e}")
    # Try calling the external command if internal fails
    print("Attempting to run conversion via CLI command...")
    import subprocess
    cmd = [
        "tensorflowjs_converter", 
        "--input_format=keras", 
        "ML/models/model.h5", 
        "static/models/baby_model"
    ]
    try:
        subprocess.run(cmd, check=True)
        print("TFJS MODEL READY")
    except subprocess.CalledProcessError as e:
        print(f"❌ CLI Conversion failed: {e}") 

print("\n🎉 Training Pipeline Complete!")
