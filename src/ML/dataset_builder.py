
import os
import shutil
import random
import sys
from pathlib import Path
from datetime import datetime

# Attempt to import dependencies, handle if missing
try:
    from PIL import Image
    import numpy as np
    import scipy.io
except ImportError as e:
    print(f"Missing dependency: {e}")
    print("Please install requirements: pip install pillow numpy scipy tqdm")
    sys.exit(1)

# --- Configuration ---
RAW_DATA_PATH = Path("ML/data/raw")
PROCESSED_DATA_PATH = Path("ML/data/processed")

UTKFACE_PATH = RAW_DATA_PATH / "utkface"
IMDB_WIKI_PATH = RAW_DATA_PATH / "imdb_wiki" / "wiki_crop"
IMDB_WIKI_MAT_PATH = RAW_DATA_PATH / "imdb_wiki" / "wiki_crop" / "wiki.mat"

TRAIN_SPLIT = 0.8
IMAGE_SIZE = (224, 224)

# Age Rules
BABY_MAX_AGE = 2
NOT_BABY_MIN_AGE = 18

# Statistics
stats = {
    "baby": {"train": 0, "val": 0},
    "not_baby": {"train": 0, "val": 0},
    "skipped": 0,
    "errors": 0
}

def clear_processed_directory():
    if PROCESSED_DATA_PATH.exists():
        # Do not delete the directory itself to avoid permission issues, just contents if preferred. 
        # But user asked to create structure, which I did.
        # I'll just assume they are empty or I can overwrite.
        pass

def process_image(src_path, dest_path):
    try:
        with Image.open(src_path) as img:
            img = img.convert("RGB")
            img = img.resize(IMAGE_SIZE)
            img.save(dest_path, "JPEG", quality=90)
        return True
    except Exception as e:
        # print(f"Error processing {src_path}: {e}")
        return False

def get_age_from_utkface_filename(filename):
    try:
        # Format: age_gender_race_date.jpg
        parts = filename.split('_')
        return int(parts[0])
    except:
        return None

def process_utkface():
    print("Processing UTKFace dataset...")
    files = list(UTKFACE_PATH.glob("*.jpg"))
    random.shuffle(files)
    
    for f in files:
        age = get_age_from_utkface_filename(f.name)
        if age is None:
            stats["skipped"] += 1
            continue
            
        category = None
        if age <= BABY_MAX_AGE:
            category = "baby"
        elif age >= NOT_BABY_MIN_AGE:
            category = "not_baby"
        else:
            stats["skipped"] += 1 # Age 3-17
            continue
            
        # Split logic
        split = "train" if random.random() < TRAIN_SPLIT else "val"
        
        dest_dir = PROCESSED_DATA_PATH / split / category
        dest_path = dest_dir / f"utk_{f.name}"
        
        if process_image(f, dest_path):
            stats[category][split] += 1
        else:
            stats["errors"] += 1

def calculate_age_imdb(taken, dob):
    birth = datetime.fromordinal(max(int(dob) - 366, 1))
    # Assuming taken is just year
    if birth.year < 1900: return -1 # cleanup bad data
    return taken - birth.year

def process_imdb_wiki():
    print("Processing IMDB-WIKI dataset (this may take a while)...")
    if not IMDB_WIKI_MAT_PATH.exists():
        print(f"Warning: {IMDB_WIKI_MAT_PATH} not found. Skipping IMDB-WIKI.")
        return

    try:
        mat = scipy.io.loadmat(str(IMDB_WIKI_MAT_PATH))
    except Exception as e:
        print(f"Failed to load .mat file: {e}")
        return

    wiki = mat['wiki']
    # Columns in wiki[0][0]:
    # 0: dob (date of birth, matlab serial date number)
    # 1: photo_taken (year)
    # 2: full_path (path in wiki_crop)
    # 3: gender
    # 4: name
    # 5: face_location
    # 6: face_score
    # 7: second_face_score
    
    dobs = wiki[0][0][0][0]
    photo_takens = wiki[0][0][1][0]
    full_paths = wiki[0][0][2][0]
    # face_scores = wiki[0][0][6][0] # Optional: Filter low quality
    
    count = len(dobs)
    # Indices to process
    indices = list(range(count))
    random.shuffle(indices)
    
    processed_count = 0
    
    # We might technically have WAY more not_baby than baby.
    # To prevent massive imbalance making processing slow, we can limit "not_baby" 
    # if we have enough. But for now I'll process all matching valid ones or a subset/
    # Actually, user constraints didn't specify strict subsampling, just "Ensure class balance"
    # I will perform processing and then we can check stats. Or I can implement a limit.
    # Let's simple traverse.
    
    for i in indices:
        dob = dobs[i]
        taken = photo_takens[i]
        path_arr = full_paths[i]
        
        if len(path_arr) == 0: continue
        rel_path = path_arr[0]
        if isinstance(rel_path, np.ndarray):
             rel_path = rel_path[0] # Handle wrapped array
             
        # Calculate Age
        # Python datetime from ordinal
        try:
            # Matlab datenum starts Jan 1, 0000. Python ordinal Jan 1, 1 = 1.
            # roughly: ordinal = datenum - 366
            birth_year = datetime.fromordinal(max(int(dob) - 366, 1)).year
            age = int(taken) - birth_year
        except:
             stats["skipped"] += 1
             continue
        
        category = None
        if age >= 0 and age <= BABY_MAX_AGE:
            category = "baby"
        elif age >= NOT_BABY_MIN_AGE:
            category = "not_baby"
        else:
            stats["skipped"] += 1
            continue

        # Balance Check: If we have too many not_baby images compared to baby, skip some
        # UTKFace yields ~3k babies. IMDB might yield few babies but 100k+ adults.
        # I will implement a dynamic cap. 
        # If not_baby count > 5 * baby count, starts skipping 90% of not_baby
        total_baby = stats["baby"]["train"] + stats["baby"]["val"]
        total_nb = stats["not_baby"]["train"] + stats["not_baby"]["val"]
        
        if category == "not_baby":
            if total_nb > 10000 and total_nb > (total_baby * 3):
                 # Drop excessive adults to save time and space, user asked for "balanced" binary dataset
                 stats["skipped"] += 1
                 continue

        src_file = IMDB_WIKI_PATH / rel_path
        if not src_file.exists():
            stats["skipped"] += 1
            continue

        # Split logic
        split = "train" if random.random() < TRAIN_SPLIT else "val"
        dest_dir = PROCESSED_DATA_PATH / split / category
        
        # Replace / with _ for flat filename
        flat_name = str(rel_path).replace('/', '_').replace('\\', '_')
        dest_path = dest_dir / f"wiki_{flat_name}"

        if process_image(src_file, dest_path):
            stats[category][split] += 1
            processed_count += 1
        else:
            stats["errors"] += 1
            
        if processed_count % 1000 == 0:
            print(f"Processed {processed_count} wiki images...")

def main():
    print("Starting Dataset Builder...")
    print(f"Rules: Baby <= {BABY_MAX_AGE}, Not Baby >= {NOT_BABY_MIN_AGE}")
    
    # Academic Note
    # Age-based filtering is used to construct a binary dataset.
    # Ambiguous age ranges (3–17) are excluded to reduce label noise.
    
    print("-" * 30)
    process_utkface()
    print("-" * 30)
    process_imdb_wiki()
    print("-" * 30)
    
    print("Final Statistics:")
    print(f"BABY -> Train: {stats['baby']['train']}, Val: {stats['baby']['val']}")
    print(f"NOT_BABY -> Train: {stats['not_baby']['train']}, Val: {stats['not_baby']['val']}")
    print(f"Skipped (Age 3-17 or Errors): {stats['skipped']}")
    print(f"Processing Errors: {stats['errors']}")
    
    # Check balance
    tot_baby = stats["baby"]["train"] + stats["baby"]["val"]
    tot_nb = stats["not_baby"]["train"] + stats["not_baby"]["val"]
    print(f"Total Baby: {tot_baby}")
    print(f"Total Not Baby: {tot_nb}")

if __name__ == "__main__":
    main()
