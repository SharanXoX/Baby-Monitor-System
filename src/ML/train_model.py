
import tensorflow as tf
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.layers import Dense, GlobalAveragePooling2D, Dropout, Input
from tensorflow.keras.models import Model
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import EarlyStopping
import os
import shutil
import math
from pathlib import Path

# --- Configuration ---
BASE_DIR = Path(os.getcwd())
DATA_DIR = BASE_DIR / "ML/data/processed"
TRAIN_DIR = DATA_DIR / "train"
VAL_DIR = DATA_DIR / "val"
MODEL_SAVE_PATH = BASE_DIR / "ML/models/saved_model"
MODEL_H5_PATH = BASE_DIR / "ML/models/model.h5"

IMG_SIZE = (224, 224)
BATCH_SIZE = 32
EPOCHS = 12 # Reduced slightly for retry speed
LEARNING_RATE = 1e-4

def main():
    print("TensorFlow Version:", tf.__version__)
    
    # 1. Data Generators
    train_datagen = ImageDataGenerator(rescale=1./255)
    val_datagen = ImageDataGenerator(rescale=1./255)

    print(f"Loading data from {TRAIN_DIR}...")
    
    train_generator = train_datagen.flow_from_directory(
        TRAIN_DIR,
        target_size=IMG_SIZE,
        batch_size=BATCH_SIZE,
        class_mode='binary',
        shuffle=True
    )

    val_generator = val_datagen.flow_from_directory(
        VAL_DIR,
        target_size=IMG_SIZE,
        batch_size=BATCH_SIZE,
        class_mode='binary',
        shuffle=False
    )

    # 2. Class Weights
    print("Class Indices:", train_generator.class_indices)
    labels = train_generator.classes
    count_baby = len(labels[labels == train_generator.class_indices['baby']])
    count_not_baby = len(labels[labels == train_generator.class_indices['not_baby']])
    total = count_baby + count_not_baby
    
    weight_0 = (1 / count_baby) * (total / 2.0)
    weight_1 = (1 / count_not_baby) * (total / 2.0)
    class_weights = {0: weight_0, 1: weight_1}
    
    print(f"Weights -> Baby: {weight_0:.2f}, Not Baby: {weight_1:.2f}")

    # 3. Model Architecture
    print("Building Model...")
    base_model = MobileNetV2(
        weights='imagenet',
        include_top=False,
        input_shape=(IMG_SIZE[0], IMG_SIZE[1], 3)
    )
    base_model.trainable = False

    x = base_model.output
    x = GlobalAveragePooling2D()(x)
    x = Dense(128, activation='relu')(x)
    x = Dropout(0.5)(x)
    predictions = Dense(1, activation='sigmoid')(x)

    model = Model(inputs=base_model.input, outputs=predictions)

    model.compile(
        optimizer=Adam(learning_rate=LEARNING_RATE),
        loss='binary_crossentropy',
        metrics=['accuracy', tf.keras.metrics.Precision(name='precision'), tf.keras.metrics.Recall(name='recall')]
    )

    # 4. Training
    print("Starting Training...")
    early_stopping = EarlyStopping(
        monitor='val_loss', 
        patience=3, 
        restore_best_weights=True,
        verbose=1
    )

    history = model.fit(
        train_generator,
        epochs=EPOCHS,
        validation_data=val_generator,
        class_weight=class_weights,
        callbacks=[early_stopping],
        verbose=1
    )

    # 5. Saving
    print("-" * 30)
    
    # Clean up previous save dir if exists to avoid errors
    if os.path.exists(MODEL_SAVE_PATH):
        print(f"Removing existing model directory: {MODEL_SAVE_PATH}")
        try:
            shutil.rmtree(MODEL_SAVE_PATH)
        except Exception as e:
            print(f"Warning: Could not remove directory: {e}")

    print(f"Saving model to {MODEL_SAVE_PATH}...")
    try:
        model.save(MODEL_SAVE_PATH, save_format='tf')
        print("Success: SavedModel format.")
    except Exception as e:
        print(f"ERROR Saving SavedModel: {e}")
    
    print(f"Saving backup to {MODEL_H5_PATH}...")
    try:
        model.save(MODEL_H5_PATH, save_format='h5')
        print("Success: H5 format.")
    except Exception as e:
        print(f"ERROR Saving H5: {e}")

    # 6. Final Summary
    print("-" * 30)
    print("TRAINING COMPLETE")
    print("-" * 30)
    
    acc = history.history['accuracy'][-1]
    val_acc = history.history['val_accuracy'][-1]
    val_prec = history.history['val_precision'][-1]
    val_recall = history.history['val_recall'][-1]
    
    print(f"Final Train Acc: {acc:.4f}")
    print(f"Final Val Acc:   {val_acc:.4f}")
    print(f"Final Val Prec:  {val_prec:.4f}")
    print(f"Final Val Recall:{val_recall:.4f}")
    
    # Save a metrics file
    with open("ML/training_metrics.txt", "w") as f:
        f.write(f"Train Acc: {acc:.4f}\n")
        f.write(f"Val Acc: {val_acc:.4f}\n")
        f.write(f"Val Prec: {val_prec:.4f}\n")
        f.write(f"Val Recall: {val_recall:.4f}\n")

if __name__ == "__main__":
    main()
