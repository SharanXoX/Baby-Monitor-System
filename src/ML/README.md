# BabyMonitor AI - Machine Learning Module

## Purpose
This module contains the experimentation, training, and evaluation pipelines for the Image Recognition feature of the Baby Monitor project. It is decoupled from the main FastAPI application to ensure a clean separation of concerns between model development and application logic.

## Problem Statement
**Binary Classification: Baby vs. Non-Baby**
The objective is to train a computer vision model that can analyze frames from the baby monitor camera and determine if a baby is present in the frame.
- **Class 0**: Non-Baby (Empty crib, adults, pets, furniture)
- **Class 1**: Baby (Infant present)

## Dataset Description
The dataset is organized into a standard directory structure for Keras/TensorFlow flows:
- **Raw Data**: `data/raw/` contains the source images separated by class.
- **Processed Data**: `data/processed/` contains resized, augmented, and normalized images ready for training (split into `train` and `val`).

## Training Strategy
- **Approach**: Transfer Learning using a lightweight pre-trained CNN (e.g., MobileNetV2 or EfficientNetB0).
- **Reasoning**: Transfer learning allows for high accuracy with a smaller dataset and reduced training time.
- **Framework**: TensorFlow / Keras (Python).

## Deployment Target
- **Platform**: TensorFlow.js (Client-Side Edge AI).
- **Workflow**:
    1. Train model in Python (`.h5` or `SavedModel`).
    2. Convert model to TensorFlow.js format (`model.json` + shards).
    3. Load model in the browser (`camera.js`) to run inference locally on the Baby Unit.

## Academic Note
Raw datasets are stored unmodified to preserve original labels.
Filtering and class construction are handled in a separate dataset
preparation stage.

The trained CNN model was converted (targeting) to TensorFlow.js format to enable
client-side (Edge AI) inference in the browser, reducing latency and
preserving user privacy. (Note: Environment specific constraints required offline conversion for deployment).
