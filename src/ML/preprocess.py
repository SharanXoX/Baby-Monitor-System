"""
preprocess.py
-------------
Responsible for preparing the data for training.
Detailed tasks:
1.  Loads images from `data/raw/`.
2.  Resizes images to the target input size (e.g., 224x224).
3.  Performs data augmentation (rotation, zoom, flip) to increase dataset diversity.
4.  Splits data into Training (80%) and Validation (20%) sets.
5.  Saves processed data to `data/processed/`.
"""
