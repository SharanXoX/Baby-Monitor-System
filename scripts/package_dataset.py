"""
Baby Monitor App - Dataset Packager
Packages the ML datasets into a separate shareable zip.
"""

import os
import zipfile
from pathlib import Path

# ── Configuration ──────────────────────────────────────────────────
PROJECT_ROOT = Path(r"C:\Users\Sharan\OneDrive\Desktop\baby")
DATASET_PATH = PROJECT_ROOT / "Baby_Monitor_App" / "ML" / "dataset"
DATA_PATH = PROJECT_ROOT / "Baby_Monitor_App" / "ML" / "data"
OUTPUT_ZIP = PROJECT_ROOT / "BabyMonitorApp_Dataset_Only.zip"

def main():
    print(f"Creating Dataset ZIP: {OUTPUT_ZIP}")
    
    if OUTPUT_ZIP.exists():
        OUTPUT_ZIP.unlink()
        
    with zipfile.ZipFile(OUTPUT_ZIP, 'w', compression=zipfile.ZIP_DEFLATED, allowZip64=True) as zf:
        # Add a helper readme inside the dataset zip
        readme_content = """# Baby Monitor AI - Dataset Package

This ZIP contains the training and raw datasets for the Baby Monitor AI.

## How to use:
1. Extract this ZIP directly into the `Baby_Monitor_App/ML/` folder of your project.
2. It should create/populate the following folders:
   - `dataset/` (Training images sorted into baby/not_baby)
   - `data/` (Raw and processed source data)

Once extracted, you can run the training scripts in `ML/scripts/`.
"""
        zf.writestr("DATASET_README.md", readme_content)

        added_count = 0
        
        # Paths to include (relative to Baby_Monitor_App/ML/)
        # We want the ZIP to contain "dataset/..." and "data/..."
        targets = [
            (DATASET_PATH, "dataset"),
            (DATA_PATH, "data")
        ]

        for source_path, top_dir in targets:
            if not source_path.exists():
                print(f"Skipping {source_path} (not found)")
                continue
                
            print(f"Adding {top_dir}...")
            for file in source_path.rglob("*"):
                if file.is_file():
                    if "__pycache__" in file.parts:
                        continue
                        
                    # Arcname should be "dataset/..." or "data/..."
                    rel_to_ml = file.relative_to(source_path.parent)
                    arcname = "/".join(rel_to_ml.parts)
                    
                    try:
                        zf.write(file, arcname)
                        added_count += 1
                        if added_count % 1000 == 0:
                            print(f"Added {added_count} files...")
                    except Exception as e:
                        print(f"Error adding {file}: {e}")

    print(f"\nDataset Packaging Complete!")
    print(f"Output: {OUTPUT_ZIP}")
    print(f"Added {added_count} files.")
    print(f"Final ZIP size: {OUTPUT_ZIP.stat().st_size / 1024 / 1024:.2f} MB")

if __name__ == "__main__":
    main()
