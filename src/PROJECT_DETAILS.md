# BabyMonitor AI — Comprehensive Project Details

---

## 1. Features of the Project

### 1.1 Real-Time Video Streaming (Baby Unit → Parent Unit)
- The Baby Unit captures the live camera feed from the device's webcam and streams it in real time to the Parent Unit over WebSockets.
- Video frames are captured from the browser's `getUserMedia` API, drawn onto a hidden HTML5 Canvas, encoded as JPEG Base64, and transmitted at **5 FPS** (one frame every 200 ms).
- The Parent Unit receives frames via WebSocket and displays them instantly in an `<img>` tag with no perceptible delay.
- **Back-pressure handling**: If the WebSocket `bufferedAmount` exceeds 64 KB, frames are dropped to prevent congestion.

### 1.2 AI-Powered Baby Detection (Vision AI)
- Every video frame streamed from the Baby Unit is also processed by a **server-side deep learning model** to classify whether a **baby** or **not baby** is present in the frame.
- The model is a **MobileNetV2-based binary classifier** trained on real-world face/age datasets.
- Classification results (label + confidence %) are broadcast to both the Baby Unit and Parent Unit in real time.

### 1.3 Motion Detection
- The Baby Unit runs a **pixel-differencing motion detection algorithm** on consecutive video frames.
- When significant pixel change is detected (threshold > 500 changed pixels), a "Motion Detected!" indicator lights up on both the Baby Unit and the Parent Unit.
- Motion state is **debounced** (anti-flicker): once triggered, the motion indicator stays active for a minimum of 2 seconds before resetting.

### 1.4 Audio Monitoring & Loud-Sound Detection
- The Baby Unit captures microphone audio via the Web Audio API (`AudioContext`, `AnalyserNode`).
- Audio frequency data is sampled every 200 ms; if the average amplitude exceeds a threshold (60), a "Loud sound detected!" alert is raised.
- Audio events are emitted to the Parent Unit over WebSocket in real time.

### 1.5 Multi-Modal Fusion (Audio + Vision)
- Alerts are **only dispatched** when **both conditions** are true simultaneously:
  1. A loud sound / cry is detected (Audio).
  2. A baby is visually confirmed in the frame (Vision AI).
- This dual-gate logic **drastically reduces false positives** from ambient noise (TV, pets, etc.).

### 1.6 Smart Alert Notifications (SMS + Email)
- When a valid alert is triggered (Audio + Baby Detected + Confidence ≥ 40%), the system sends:
  - **SMS** via the **Twilio API**.
  - **Email** via **Gmail SMTP** (SSL on port 465).
- Alerts contain the confidence percentage, a unique alert ID, timestamp, and a direct link to the live monitor stream.
- A **race-safe cooldown** (default 30 seconds, configurable) prevents duplicate alerts using a thread lock.
- Alert dispatch runs as **FastAPI BackgroundTasks** (truly non-blocking).

### 1.7 Alert History & Persistence
- Every alert is logged to a **SQLite** database (`alerts.db`) with fields: alert ID, timestamp, audio level, and confidence score.
- The Parent Unit displays recent alert history fetched from the `/api/history` REST endpoint.

### 1.8 User Authentication
- Access to the Baby Unit and Parent Unit interfaces is protected by a login page.
- Credentials are verified against the SQLite database using **bcrypt password hashing** (via the `passlib` library).
- Default credentials: `admin` / `parent123`.

### 1.9 Health Monitoring Endpoint
- A `/health` REST endpoint exposes:
  - Server running status
  - ML model loaded status
  - Active WebSocket connection count
  - Server uptime
  - Alert configuration (cooldown, confidence threshold, confidence margin)

### 1.10 Simulation Mode
- The Baby Unit supports uploading a pre-recorded video file for testing motion detection and the full pipeline without requiring a physical webcam.

### 1.11 Single-Image Baby Test
- A file upload button on the Baby Unit allows testing the ML model with a single image via the `/api/predict-baby` REST API endpoint.

---

## 2. Algorithms Used, Why They Are Used, and How They Work

### 2.1 MobileNetV2 — Transfer Learning (Baby vs Not-Baby Classification)

**Why it is used:**
MobileNetV2 is a lightweight, pre-trained Convolutional Neural Network (CNN) designed for mobile and edge deployment. It provides high accuracy with low computational cost, making it ideal for real-time baby detection on a web-based monitoring system.

**How it works:**
- MobileNetV2 uses **Depthwise Separable Convolutions** to dramatically reduce the number of parameters and computations compared to standard convolutions. A normal convolution applies a filter across all input channels simultaneously. Depthwise Separable Convolutions split this into two steps: (a) a depthwise convolution that applies a single filter per input channel, and (b) a pointwise 1×1 convolution that combines the outputs.
- The network also employs **Inverted Residual Blocks** with linear bottlenecks. These blocks first expand the input channels with a 1×1 convolution, then apply a depthwise convolution, and finally project back to a lower dimension. A residual (skip) connection is added between the input and output of each block.
- **Pre-trained on ImageNet** (1.4 million images, 1000 classes), the model already understands low-level features (edges, textures) and mid-level features (faces, body shapes). This knowledge is transferred to the baby detection task.

**Two-Phase Training Strategy:**

| Phase | Description | Epochs | Learning Rate | Layers Trained |
|-------|-------------|--------|---------------|----------------|
| Phase 1 — Transfer Learning | Base model frozen; only the custom classification head is trained. | 3 | 1e-3 (High) | Classifier head only |
| Phase 2 — Fine-Tuning | Top 50 layers of MobileNetV2 unfrozen and fine-tuned with a very low learning rate. | 12 | 1e-5 (Low) | Top 50 layers + head |

**Custom Classifier Head Architecture:**
```
MobileNetV2 Output → GlobalAveragePooling2D → BatchNormalization → Dropout(0.5) → Dense(1, sigmoid)
```

**Decision Threshold:**
- The optimal threshold is set at **0.35** (rather than the default 0.5) with a **confidence margin of 0.05**.
- Prediction score < 0.35 AND distance from threshold > 0.05 → **BABY**  
- Otherwise → **NOT BABY**
- This threshold was tuned to maximize baby recall (detection rate).

---

### 2.2 Temporal Smoothing with Majority Voting (Prediction Stabilization)

**Why it is used:**
Individual frame-level predictions can fluctuate due to camera angle, lighting, or motion blur. This algorithm smooths predictions over time to provide a stable classification.

**How it works:**
- A **sliding window buffer** of the last 7 predictions is maintained (implemented as a Python `deque(maxlen=7)`).
- Each new prediction is appended to the buffer.
- A **majority vote** is taken across the buffer: if more predictions say "BABY" than "NOT BABY", the stable output is "BABY", and vice versa.
- The stable classification is only broadcast to clients when:
  - The status has **changed** from the previous broadcast, AND
  - A **cooldown of 0.5 seconds** has elapsed since the last broadcast.

---

### 2.3 Frame-Differencing Motion Detection

**Why it is used:**
To detect physical movement in the baby's environment (e.g., the baby moving in the crib) without needing a dedicated motion sensor.

**How it works:**
1. Each video frame is drawn onto a 320×240 canvas.
2. The pixel data (`ImageData`) of the current frame is compared against the previous frame.
3. For every 16th pixel (sub-sampled for performance), the absolute differences in R, G, and B channels are computed.
4. If the sum of RGB differences exceeds a per-pixel threshold of **50**, that pixel is considered "changed".
5. If the total count of changed pixels exceeds **500**, motion is declared.
6. Motion detection is **debounced**: once triggered, the "Motion Detected" state is held for 2 seconds before resetting.

---

### 2.4 RMS-Based Audio Level Detection

**Why it is used:**
To detect loud sounds (such as a baby crying) from the microphone input in real time.

**How it works:**
1. The browser captures microphone audio via `getUserMedia({ audio: true })`.
2. An `AudioContext` and `AnalyserNode` (FFT size 256, smoothing 0.8) are created.
3. Every 200 ms, frequency bin data is read (`getByteFrequencyData`).
4. The **average amplitude** across all frequency bins is computed.
5. If the average exceeds a threshold of **60**, a "Loud sound detected!" alert is raised.
6. This audio event is then cross-checked with the Vision AI baby detection state before dispatching a notification (Multi-Modal Fusion).

---

### 2.5 Bcrypt Password Hashing (Authentication)

**Why it is used:**
To securely store user passwords in the database, ensuring they cannot be recovered even if the database is compromised.

**How it works:**
- Bcrypt is a one-way hash function based on the Blowfish cipher.
- When a user is created, the plaintext password is hashed using `passlib.context.CryptContext(schemes=["bcrypt"])`.
- During login, the provided password is hashed and compared with the stored hash using constant-time comparison.
- Bcrypt automatically applies a random **salt** and a configurable **work factor** (cost), making brute-force attacks computationally expensive.

---

### 2.6 Class-Balanced Training with Weighted Loss

**Why it is used:**
The dataset may have an imbalanced number of baby vs. not-baby images. Without compensation, the model would be biased toward the majority class.

**How it works:**
- Scikit-learn's `compute_class_weight('balanced', ...)` calculates inverse-frequency weights for each class.
- These weights are passed to `model.fit(class_weight=...)`, so the loss function penalizes misclassification of the minority class more heavily.

---

### 2.7 Data Augmentation

**Why it is used:**
To artificially increase the diversity of training images and prevent the model from overfitting to specific orientations, lighting, or positions.

**Augmentation techniques applied during training:**

| Technique | Value | Purpose |
|-----------|-------|---------|
| Rotation | ±20° | Handle tilted camera angles |
| Width Shift | ±15% | Handle horizontal displacement |
| Height Shift | ±15% | Handle vertical displacement |
| Shear | 15% | Simulate perspective distortion |
| Zoom | ±20% | Handle distance variation |
| Horizontal Flip | Yes | Mirror images for symmetry |
| Brightness | 0.8–1.2 | Simulate lighting changes |

---

## 3. Datasets Used

### 3.1 UTKFace Dataset
- **Source**: Large-scale face dataset with age, gender, and ethnicity labels.
- **Size**: ~20,000+ images covering ages 0 to 116.
- **Format**: Filenames encode age (e.g., `2_0_0_20170104213421574.jpg` → age 2).
- **Usage in this project**:
  - Images with age **≤ 2 years** → classified as **"baby"**
  - Images with age **≥ 18 years** → classified as **"not_baby"**
  - Ages **3–17 are excluded** to reduce label noise and ambiguity.

### 3.2 IMDB-WIKI Dataset
- **Source**: The largest publicly available dataset of face images with age and gender labels, collected from IMDB and Wikipedia.
- **Size**: ~500,000+ images.
- **Format**: Metadata stored in MATLAB `.mat` files with date-of-birth and photo-taken year fields; age is computed as `photo_taken_year − birth_year`.
- **Usage in this project**:
  - Same age filtering rules as UTKFace (≤ 2 → baby, ≥ 18 → not_baby).
  - A **dynamic balance cap** is applied: if `not_baby` count exceeds 3× `baby` count AND total `not_baby` > 10,000, excess adult images are dropped.

### 3.3 Dataset Processing Pipeline
- Located in: `ML/scripts/dataset_builder.py`
- Images are resized to **224×224 pixels** and saved as JPEG (quality 90).
- Data is split **80/20** into training and validation sets.
- Final processed structure:
  ```
  ML/data/processed/
  ├── train/
  │   ├── baby/
  │   └── not_baby/
  └── val/
      ├── baby/
      └── not_baby/
  ```

### 3.4 Training Results (Last Training Run)
| Metric | Value |
|--------|-------|
| Validation Accuracy | 77.37% |
| Precision | 83.56% |
| Recall | 72.73% |
| AUC (Area Under Curve) | 0.8748 |
| F1-Score | 77.77% |
| Baby Recall | 83.37% |
| Not-Baby Recall | 74.85% |

---

## 4. Programming Languages Used

| Language | Usage |
|----------|-------|
| **Python** | Backend server (FastAPI), ML model training (TensorFlow/Keras), inference pipeline, database management, alert dispatch, dataset preprocessing |
| **JavaScript** | Frontend logic: camera capture, WebSocket streaming, motion detection, audio monitoring, real-time UI updates (Baby Unit `camera.js`, Parent Unit `monitor.js`) |
| **HTML** | Page templates: Login page (`login.html`), Dashboard menu (`menu.html`), Baby Unit camera page (`camera.html`), Parent Unit monitor page (`monitor.html`) |
| **CSS** | UI styling and layout (`static/css/style.css`) |
| **SQL** | Database schema and queries for SQLite (users table, alerts table) |
| **Batch Script** | Windows batch file for running the retraining pipeline (`run_retraining.bat`) |

---

## 5. Where Have These Algorithms Been Implemented (File Locations)

### 5.1 MobileNetV2 Baby Classifier — Training
| File | Description |
|------|-------------|
| `ML/scripts/train_improved.py` | Complete training pipeline: data loading, model building (MobileNetV2 + custom head), two-phase training, evaluation, confusion matrix, model saving, and TensorFlow.js conversion |
| `ML/scripts/dataset_builder.py` | Dataset construction from UTKFace and IMDB-WIKI with age-based filtering |
| `ML/scripts/finalize_training.py` | Final training steps and model finalization |

### 5.2 MobileNetV2 Baby Classifier — Inference
| File | Description |
|------|-------------|
| `ml_inference.py` | **Primary server-side inference module**. Loads `ML/models/model.keras`, preprocesses incoming frames using `mobilenet_v2.preprocess_input`, runs prediction, applies optimal threshold (0.35) with confidence margin (0.05) |
| `baby_model.py` | **Secondary inference module** for the `/api/predict-baby` REST endpoint. Loads `ML/models/model.h5`, uses `load_img` for preprocessing, applies standard 0.5 threshold |

### 5.3 Temporal Smoothing (Majority Voting)
| File | Location |
|------|----------|
| `main.py` | Lines 264–322, inside the `websocket_camera_endpoint` function. Uses a `deque(maxlen=7)` buffer and majority vote logic |

### 5.4 Motion Detection (Frame Differencing)
| File | Location |
|------|----------|
| `static/js/camera.js` | Lines 343–398, inside the `processVideoFrame` function. Compares consecutive frames pixel-by-pixel |

### 5.5 Audio Level Detection
| File | Location |
|------|----------|
| `static/js/camera.js` | Lines 140–207, inside the audio enable button event handler. Uses Web Audio API `AnalyserNode` |

### 5.6 Multi-Modal Fusion (Audio + Vision Gate)
| File | Location |
|------|----------|
| `static/js/camera.js` | Lines 178–196. Alert is sent only when `systemState.babyDetected` is true AND loud sound is detected |
| `main.py` | Lines 368–383. Server-side validation: alert type must be "audio", baby status must be "BABY", and confidence must be ≥ 0.40 |

### 5.7 Alert Notifications (SMS + Email)
| File | Description |
|------|-------------|
| `main.py` | Lines 77–134: `send_sms_alert()` (Twilio) and `send_email_alert()` (Gmail SMTP). Lines 346–424: `/api/alert` endpoint with cooldown and background dispatch |
| `alerts.py` | Legacy alert dispatch module with `send_alert()`, `send_sms_twilio()`, and `send_email_smtp()` |

### 5.8 Database & Authentication
| File | Description |
|------|-------------|
| `database.py` | SQLite initialization, user table, alert logging, bcrypt password hashing, user verification |

### 5.9 WebSocket Communication
| File | Description |
|------|-------------|
| `main.py` | Lines 170–205: `ConnectionManager` class for managing WebSocket connections, broadcasting frames and JSON messages. Lines 260–344: WebSocket endpoints `/ws/camera` and `/ws/monitor` |
| `static/js/camera.js` | Lines 261–338: WebSocket client on Baby Unit, frame throttling, back-pressure handling |
| `static/js/monitor.js` | Lines 36–154: WebSocket client on Parent Unit, message routing and state management |

### 5.10 Model Evaluation
| File | Description |
|------|-------------|
| `ML/evaluation/evaluate_model.py` | Standalone model evaluation: confusion matrix generation, precision/recall/F1 calculation, error analysis report |

### 5.11 Model Conversion
| File | Description |
|------|-------------|
| `ML/scripts/convert_tfjs.py` | TensorFlow.js conversion script |
| `ML/scripts/convert_h5_to_saved_model.py` | H5 to SavedModel conversion |
| `ML/scripts/convert_via_tflite.py` | TFLite conversion |

---

## 6. Different AI / ML Technologies Used

### 6.1 TensorFlow / Keras (Server-Side AI)
- **Purpose**: Training and running the baby vs. not-baby image classification model.
- **Version**: TensorFlow 2.x with Keras API.
- **Usage**:
  - `tf.keras.applications.MobileNetV2` — Pre-trained base model.
  - `tf.keras.preprocessing.image.ImageDataGenerator` — Data loading and augmentation.
  - `tf.keras.layers` — Custom classifier head (`GlobalAveragePooling2D`, `BatchNormalization`, `Dropout`, `Dense`).
  - `tf.keras.callbacks` — `EarlyStopping`, `ReduceLROnPlateau`, `ModelCheckpoint` for training control.
  - `tf.keras.metrics` — `Precision`, `Recall`, `AUC` for evaluation.
  - `tf.image.resize` and `tf.keras.applications.mobilenet_v2.preprocess_input` — Inference preprocessing.
- **Model Formats Saved**: `.keras`, `.h5`, SavedModel, TFLite (`.tflite`), TensorFlow.js.

### 6.2 TensorFlow.js (Client-Side AI — Previously Used)
- **Purpose**: Initially used for running baby detection directly in the browser (Edge AI).
- **Note**: The project transitioned to **server-side inference** for better accuracy and consistency. TensorFlow.js model files are still generated during training for potential future use.

### 6.3 Scikit-learn (Training Utilities)
- **Purpose**: Model evaluation and dataset balancing.
- **Usage**:
  - `classification_report` — Precision, recall, F1-score per class.
  - `confusion_matrix` — Visualizing true/false positives and negatives.
  - `recall_score` — Per-class recall calculation.
  - `class_weight.compute_class_weight` — Balancing imbalanced classes during training.

### 6.4 Web Audio API (Browser-Based Audio AI)
- **Purpose**: Real-time audio capture and frequency analysis for cry/loud-sound detection.
- **Components**: `AudioContext`, `AnalyserNode`, `MediaStreamSource`.
- **Logic**: FFT-based frequency analysis with amplitude thresholding.

### 6.5 Pillow (PIL) & NumPy (Image Processing)
- **Purpose**: Image loading, resizing, format conversion, and array manipulation for both training data preparation and inference.

### 6.6 MobileNetV2 (Pre-Trained CNN Architecture)
- **Source**: Google AI, published in 2018.
- **Pre-training**: ImageNet dataset (1.4 million images, 1000 categories).
- **Architecture**: 53 layers, ~3.4 million parameters, optimized for mobile/embedded devices.
- **Key Innovation**: Inverted Residual Blocks with Linear Bottlenecks + Depthwise Separable Convolutions.

### 6.7 Twilio API (Communication AI)
- **Purpose**: Sending SMS notifications to parents when a baby cry alert is triggered.
- **Integration**: Via the `twilio` Python SDK (`twilio.rest.Client`).

### 6.8 Gmail SMTP (Email Notifications)
- **Purpose**: Sending email alerts with alert details and live stream links.
- **Integration**: Python `smtplib` with SSL encryption.

---

## 7. Summary Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                       BABY MONITOR AI SYSTEM                        │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────────┐     WebSocket      ┌──────────────────────┐  │
│  │   BABY UNIT       │ ═══════════════>  │   FastAPI SERVER      │  │
│  │  (Browser)        │   Video Frames     │   (Python)            │  │
│  │                   │   + Audio Events   │                       │  │
│  │  • Camera Feed    │   + Motion Events  │  • ML Inference       │  │
│  │  • Mic Capture    │                    │    (MobileNetV2)      │  │
│  │  • Motion Detect  │ <═══════════════  │  • Temporal Smoothing │  │
│  │  • Audio Detect   │  Vision Updates    │  • Alert Dispatch     │  │
│  └──────────────────┘                    │  • SQLite Logging     │  │
│                                          │  • User Auth          │  │
│                                          └──────────┬───────────┘  │
│                                                     │              │
│                                          ┌──────────▼───────────┐  │
│  ┌──────────────────┐     WebSocket      │  PARENT UNIT          │  │
│  │  NOTIFICATIONS    │ <════════════════ │  (Browser)            │  │
│  │                   │                    │                       │  │
│  │  • Twilio SMS     │                    │  • Live Video Stream  │  │
│  │  • Gmail Email    │                    │  • Status Dashboard   │  │
│  │  • SQLite Log     │                    │  • Alert History      │  │
│  └──────────────────┘                    └──────────────────────┘  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 8. Technology Stack Summary

| Layer | Technology |
|-------|-----------|
| Backend Framework | FastAPI (Python) |
| Web Server | Uvicorn (ASGI) |
| ML Framework | TensorFlow / Keras |
| Pre-trained Model | MobileNetV2 (ImageNet) |
| Real-Time Communication | WebSockets |
| Database | SQLite |
| Password Security | bcrypt (passlib) |
| SMS Alerts | Twilio REST API |
| Email Alerts | Gmail SMTP (SSL) |
| Frontend | HTML5, CSS3, JavaScript (Vanilla) |
| Audio Processing | Web Audio API |
| Video Capture | MediaDevices API (getUserMedia) |
| Image Processing | Pillow, NumPy |
| Model Evaluation | Scikit-learn, Matplotlib, Seaborn |
| Environment Config | python-dotenv |
| Template Engine | Jinja2 |

---

*Document generated for the BabyMonitor AI project.*
*Last updated: February 2026*
