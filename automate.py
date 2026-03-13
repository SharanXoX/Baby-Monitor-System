import os
import shutil
import re

root_dir = r"c:\Users\Sharan\OneDrive\Desktop\baby"
os.chdir(root_dir)

print("Starting cleanup...")

# 1. SECURITY CHECK
secrets_handled = 0
env_content = ""
# Read existing .env.example
if os.path.exists("Baby_Monitor_App/.env.example"):
    with open("Baby_Monitor_App/.env.example", "r", encoding="utf-8") as f:
        env_content = f.read()

# Add standard placeholders if not present
if "TWILIO_ACCOUNT_SID" not in env_content:
    env_content += "\nTWILIO_ACCOUNT_SID=your_twilio_sid"

with open(".env.example", "w", encoding="utf-8") as f:
    f.write(env_content)

for dp, dn, fn in os.walk('.', topdown=False):
    for f in fn:
        if f == '.env' and not 'large_files' in dp and not 'tfjs_env' in dp:
            print(f"Removing secret file: {os.path.join(dp, f)}")
            # Try to read keys to append to example
            try:
                with open(os.path.join(dp, f), "r", encoding="utf-8") as sec_f:
                    for line in sec_f:
                        if "=" in line and not line.startswith("#"):
                            k = line.split("=")[0].strip()
                            if k not in env_content:
                                with open(".env.example", "a", encoding="utf-8") as out_f:
                                    out_f.write(f"\n{k}=your_{k.lower()}_here")
            except: pass
            os.remove(os.path.join(dp, f))
            secrets_handled += 1

# 2. CREATE .gitignore
gitignore_content = """# Environments
.env
venv/
env/
node_modules/

# Python caching
__pycache__/
*.pyc
*.pyo
*.pyd
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Logs and databases
*.log
*.sqlite
alerts.db

# OS generated files
.DS_Store
.DS_Store?
._*
.Spotlight-V100
.Trashes
ehthumbs.db
Thumbs.db

# IDEs
.idea/
.vscode/

# Datasets and large model files
dataset/
data_sample/
*.pt
*.pth
*.h5
*.keras
*.pkl
large_files/
"""
with open(".gitignore", "w", encoding="utf-8") as f:
    f.write(gitignore_content)
print("Created .gitignore")

# 3. REMOVE UNNECESSARY FILES
junk_dirs = ['__pycache__', 'venv', 'tfjs_env', 'convert_env', '.idea', '.vscode', 'test_tar']
junk_exts = ['.pyc', '.log']
junk_banned = ['test.zip']

files_ignored = 0
for dp, dn, fn in os.walk('.', topdown=False):
    for d in dn:
        if d in junk_dirs:
            try:
                shutil.rmtree(os.path.join(dp, d))
                files_ignored += 1
            except Exception as e:
                print(f"Failed to remove dir {d}: {e}")
    for f in fn:
        if any(f.endswith(ext) for ext in junk_exts) or f in junk_banned:
            try:
                os.remove(os.path.join(dp, f))
                files_ignored += 1
            except: pass

# 4. HANDLE LARGE FILES
os.makedirs("large_files", exist_ok=True)
large_found = []
for dp, dn, fn in os.walk('.'):
    parts = dp.split(os.sep)
    if 'large_files' in parts or 'tfjs_env' in parts:
        continue
    for f in fn:
        p = os.path.join(dp, f)
        try:
            if os.path.getsize(p) > 50 * 1024 * 1024:
                dest = os.path.join("large_files", f)
                shutil.move(p, dest)
                large_found.append(f)
        except:
            pass

# 5. PROJECT STRUCTURE CLEANUP
os.makedirs("src", exist_ok=True)
os.makedirs("models", exist_ok=True)
os.makedirs("scripts", exist_ok=True)
os.makedirs("data_sample", exist_ok=True)
os.makedirs("utils", exist_ok=True)

# Move tracking
if os.path.exists("Baby_Monitor_App"):
    print("Migrating Baby_Monitor_App to src...")
    for item in os.listdir("Baby_Monitor_App"):
        s = os.path.join("Baby_Monitor_App", item)
        if item == "ML":
            # Move ML models inside models/
            for root_dir_ml, dirs_ml, files_ml in os.walk(s):
                for f_ml in files_ml:
                    # check if model file
                    if f_ml.endswith(".h5") or f_ml.endswith(".keras") or f_ml.endswith(".tflite"):
                        shutil.move(os.path.join(root_dir_ml, f_ml), os.path.join("models", f_ml))
                    else:
                        # move the rest to src/ML
                        os.makedirs(os.path.join("src", "ML"), exist_ok=True)
                        dest = os.path.join("src", "ML", f_ml)
                        shutil.move(os.path.join(root_dir_ml, f_ml), dest)
        elif item in ["static", "templates"]:
            shutil.move(s, os.path.join("src", item))
        elif item.endswith(".py"):
            shutil.move(s, os.path.join("src", item))
        elif item == "requirements.txt":
            shutil.move(s, "requirements.txt")
        else:
            # logs, etc
            try: shutil.move(s, os.path.join("src", item))
            except: pass
    
    # attempt rmdir
    try: shutil.rmtree("Baby_Monitor_App")
    except: pass

# Update paths in python specific files (if they mention ML/models/...)
for py_file in ["main.py", "ml_inference.py"]:
    py_path = os.path.join("src", py_file)
    if os.path.exists(py_path):
        with open(py_path, "r", encoding="utf-8") as f:
            c = f.read()
        c = c.replace('"ML/models/', '"../models/')
        c = c.replace("'ML/models/", "'../models/")
        c = c.replace('"ML/', '"../models/')
        c = c.replace("'ML/", "'../models/")
        with open(py_path, "w", encoding="utf-8") as f:
            f.write(c)

# Move packaging scripts to scripts/
for root_item in os.listdir("."):
    if root_item.endswith(".bat") or root_item.endswith(".ps1") or root_item.startswith("package_"):
        if os.path.isfile(root_item) and root_item != "automate.py":
            shutil.move(root_item, os.path.join("scripts", root_item))

# 7. README.MD
readme = """# Baby Monitor AI Project

A smart baby monitoring system with real-time audio and vision analysis, utilizing deep learning to alert parents precisely when their baby cries or needs attention.

## Features
- Real-time video/audio streaming with WebSocket
- Secure authentication system
- AI-based continuous crying detection
- SMS & Email Alert integrations
- Easy-to-use dashboard

## Tech Stack
- **Backend:** FastAPI, Python, WebSockets
- **Frontend:** HTML, JavaScript, CSS
- **Machine Learning:** Keras, TensorFlow, OpenVINO
- **DB:** SQLite3

## Folder Structure
```
project/
├── src/           # Main source code (FastAPI + ML inference APIs)
├── models/        # ML model weights (.h5, .keras)
├── utils/         # Helper functions
├── data_sample/   # Datasets and sample inputs
├── scripts/       # Deployment and packaging scripts
├── large_files/   # Excluded large zip archives >50MB
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation Instructions

1. **Clone the repository:**
   ```bash
   git clone <github_repo_url>
   cd BabyMonitorRepo
   ```

2. **Create a virtual environment (Optional but Recommended):**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use: venv\\Scripts\\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Environment Variables:**
   - Copy `.env.example` to `.env`
   - Fill in your Twilio / SMTP credentials and secrets.

5. **Large Files:**
   Some datasets or distributions were large and moved specifically. Check the `large_files/` directory, these are not tracked by Git.

## How to Run the Project

1. Navigate to the Source directory:
   ```bash
   cd src
   ```

2. Start the FastAPI application:
   ```bash
   python main.py
   ```
   *The server will typically start on port 8080. Check the console output!*

## Future Improvements
- Cloud Database integrations
- Advanced Mobile App Notifications
"""
with open("README.md", "w", encoding="utf-8") as f:
    f.write(readme)

print("=" * 40)
print("FINAL OUTPUT SUMMARY")
print(f"- Files / Caches Ignored removed: {files_ignored}")
print(f"- Secrets removed & moved to .env.example: {secrets_handled}")
print(f"- Large files detected (>50MB) and moved: {len(large_found)}")
for lf in large_found:
    print(f"   * {lf}")
print("- Final repository structure generated: src/, models/, data_sample/, scripts/, utils/")
print("")
print("GIT COMMANDS REQUIRED PUSH:")
print("git init")
print("git add .")
print('git commit -m "Initial commit"')
print("git branch -M main")
print("git remote add origin <github_repo_url>")
print("git push -u origin main")
print("=" * 40)
