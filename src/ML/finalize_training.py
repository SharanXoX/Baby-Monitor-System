
import os
import sys
import json
import numpy as np
import tensorflow as tf
from tensorflow.keras.models import load_model, Model 
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from sklearn.metrics import classification_report, confusion_matrix

# PATCH: Patch numpy
try:
    np.object = object
    np.bool = bool
    np.int = int
    np.float = float
    np.typeDict = np.sctypeDict
except AttributeError:
    pass

# Ensure correct paths
BASE_DIR = os.getcwd() # c:/Users/Sharan/OneDrive/Desktop/desktop/baby/Baby_Monitor_App
DATA_DIR = os.path.join(BASE_DIR, "ML", "dataset")
MODEL_PATH = os.path.join(BASE_DIR, "ML", "models", "model.h5")
OUTPUT_DIR = os.path.join(BASE_DIR, "static", "models", "baby_model")
RESULTS_FILE = os.path.join(BASE_DIR, "results.json")

def main():
    print("Starting Evaluation and Conversion...")

    if not os.path.exists(MODEL_PATH):
        print(f"Model file not found at {MODEL_PATH}")
        return

    # Load Model
    print(f"Loading model from {MODEL_PATH}...")
    model = load_model(MODEL_PATH)
    
    # Validation Generator
    # Note: Using preprocessing function matching training
    val_datagen = ImageDataGenerator(
        preprocessing_function=tf.keras.applications.mobilenet_v2.preprocess_input,
        validation_split=0.2
    )

    validation_generator = val_datagen.flow_from_directory(
        DATA_DIR,
        target_size=(224, 224),
        batch_size=32,
        class_mode='binary',
        subset='validation',
        shuffle=False
    )

    if validation_generator.samples == 0:
        print("No validation samples found. Ensure validation_split is correct.")
        return

    # Evaluation
    print("Evaluating model...")
    results = model.evaluate(validation_generator)
    
    loss = float(results[0])
    acc = float(results[1])
    
    val_prec = 0.0
    val_rec = 0.0
    
    if len(results) >= 4:
         val_prec = float(results[2])
         val_rec = float(results[3])
    
    val_auc = 0.0
    if len(results) >= 5:
        val_auc = float(results[4])
        
    print(f"Final Validation Accuracy: {acc*100:.2f}%")
    print(f"Final Precision: {val_prec*100:.2f}%")
    print(f"Final Recall: {val_rec*100:.2f}%")
    print(f"Final AUC: {val_auc:.4f}")
    
    F1 = 2 * (val_prec * val_rec) / (val_prec + val_rec + 1e-7)
    print(f"Final F1-Score: {F1*100:.2f}%")

    # Confusion Matrix
    print("Generating Confusion Matrix...")
    validation_generator.reset()
    Y_pred = model.predict(validation_generator)
    y_pred = (Y_pred > 0.5).astype(int).reshape(-1)
    y_true = validation_generator.classes
    
    cm = confusion_matrix(y_true, y_pred)
    
    # Calculate Per-Class Recall manually
    # Class 0: Baby, Class 1: Not Baby
    tn, fp, fn, tp = cm.ravel()
    recall_baby = tn / (tn + fp) if (tn + fp) > 0 else 0
    recall_not_baby = tp / (tp + fn) if (tp + fn) > 0 else 0
    
    print("Confusion Matrix:")
    print(cm)
    print(f"Recall Baby: {recall_baby*100:.2f}%")
    print(f"Recall Not Baby: {recall_not_baby*100:.2f}%")

    # Save Results
    output_data = {
        "accuracy": acc,
        "precision": val_prec,
        "recall": val_rec,
        "auc": val_auc,
        "f1_score": F1,
        "confusion_matrix": cm.tolist(),
        "recall_baby": recall_baby,
        "recall_not_baby": recall_not_baby
    }
    # --- THRESHOLD OPTIMIZATION ---
    print("\nOptimizing Decision Threshold...")
    from sklearn.metrics import roc_curve, accuracy_score, precision_score, recall_score
    
    fpr, tpr, thresholds = roc_curve(y_true, Y_pred)
    # Youden's J statistic = TPR - FPR
    J = tpr - fpr
    ix = np.argmax(J)
    best_thresh = thresholds[ix]
    print(f"Best Threshold (Youden's J): {best_thresh:.6f}")
    
    # Apply best threshold
    y_pred_opt = (Y_pred >= best_thresh).astype(int).reshape(-1)
    
    # Recalculate metrics
    acc_opt = accuracy_score(y_true, y_pred_opt)
    prec_opt = precision_score(y_true, y_pred_opt) # Precision for Class 1 (Not Baby)
    rec_opt = recall_score(y_true, y_pred_opt)     # Recall for Class 1 (Not Baby)
    
    cm_opt = confusion_matrix(y_true, y_pred_opt)
    tn, fp, fn, tp = cm_opt.ravel()
    
    # Class 0: Baby
    recall_baby_opt = tn / (tn + fp) if (tn + fp) > 0 else 0
    # Class 1: Not Baby
    recall_not_baby_opt = tp / (tp + fn) if (tp + fn) > 0 else 0
    
    print("\nMetrics at Optimal Threshold:")
    print(f"   - Accuracy: {acc_opt*100:.2f}%")
    print(f"   - Precision (Not Baby): {prec_opt*100:.2f}%")
    print(f"   - Recall (Baby): {recall_baby_opt*100:.2f}%")
    print(f"   - Recall (Not Baby): {recall_not_baby_opt*100:.2f}%")
    
    print("\nConfusion Matrix (Optimal):")
    print(cm_opt)
    
    # Save best threshold
    thresh_file = os.path.join("ML", "models", "best_threshold.txt")
    with open(thresh_file, "w") as f:
        f.write(str(best_thresh))
    print(f"\nSaved best threshold to {thresh_file}")
    
    # Update Results JSON
    output_data["best_threshold"] = float(best_thresh)
    output_data["accuracy_opt"] = acc_opt
    output_data["recall_baby_opt"] = recall_baby_opt
    output_data["recall_not_baby_opt"] = recall_not_baby_opt
    
    with open(RESULTS_FILE, "w") as f:
        json.dump(output_data, f, indent=4)
        print(f"Updated results JSON: {RESULTS_FILE}")

    # Conversion (Skip if only optimizing)
    # ...

if __name__ == "__main__":
    main()
