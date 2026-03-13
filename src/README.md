# BabyMonitor AI - Advanced Intelligent Monitoring System

## Project Overview
This project is an advanced, AI-powered Baby Monitoring System designed to provide real-time audio/visual monitoring with intelligent cry detection. Unlike standard monitors, this system leverages Machine Learning (TensorFlow.js/YAMNet) to specifically distinguish baby cries from other background noises, reducing false alarms.

## Key Features

### 1. AI-Powered Cry Detection (Edge AI)
- **Technology**: Uses TensorFlow.js and YAMNet (Year-wise Audio classification with Machine Learning) running directly in the browser (Client-Side).
- **Benefit**: Audio is analyzed locally on the "Baby Unit" device, ensuring low latency and privacy.
- **Logic**: A 2-stage gate is implemented:
    1.  **RMS Gate**: Triggered only when volume exceeds a threshold (0.02) to save CPU.
    2.  **Classification**: Inference runs to classify audio. Alerts are only sent if "Baby cry" is detected with >60% confidence.

### 2. Dual-Unit Architecture
- **Baby Unit**: Acts as the sender. Captures camera feed and microphone audio.
- **Parent Unit**: Acts as the receiver. Displays live video stream and alert history.
- **Communication**: Uses **WebSockets** for real-time, low-latency video streaming (MJPEG-over-WebSocket).

### 3. Smart Alerts & History
- **Notifications**: Integrated with **SMTP (Email)** and **Twilio (SMS)** for real-time alerts.
- **Persistence**: All alert timestamps and confidence scores are logged to **SQLite**.

### 4. Multi-Modal Logic Fusion (Audio + Vision)
- **Constraint**: Alerts are only dispatched if **Audio Cry** is detected AND **Visual Baby Presence** is confirmed.
- **Benefit**: Drastically reduces false positives from ambient noise (TV, Pets).

### 5. Security

### 4. Security
- **Authentication**: User logins are verified against a database of hashed passwords using **bcrypt**.
- **Default User**: `admin` / `parent123` (Change upon first deployment).
- **Environment**: Sensitive API keys are stored in a `.env` file, not hardcoded.

## System Architecture

```
[ Baby Unit Device ]       [ Server (FastAPI) ]        [ Parent Unit Device ]
       |                            |                            |
   (Cam/Mic)                        |                            |
       | --(WebSockets Video)---->  |  --(Broadcast Stream)-->   |
       |                            |                            |
   [AI Model]                       |                            |
       | --(POST /api/alert)----->  |  --(Update History)---->   |
       |                            |                            |
                                 [SQLite DB]
```

## Installation & Setup

1.  **Prerequisites**: Python 3.9+, pip.
2.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```
3.  **Configuration**:
    - Rename `.env.example` to `.env`.
    - Fill in your Email/Twilio credentials (optional, system works without them).
4.  **Run Server**:
    ```bash
    python main.py
    ```
5.  **Access**:
    - Open `http://localhost:8000` in your browser.
    - Login with `admin` / `parent123`.

## File Structure
- `main.py`: FastAPI backend, WebSocket manager, and Auth routes.
- `database.py`: Database handling (Users, Alerts).
- `alerts.py`: Notification dispatch logic.
- `static/js/camera.js`: Core AI & Streaming logic for Baby Unit.
- `static/js/monitor.js`: Viewer & Status logic for Parent Unit.

## Academic Notes
- **Limitations**: This is a prototype and not a certified medical device.
- **Future Scope**: Integration with Tuya/IoT lights, heart rate monitoring via vision.

## Academic Disclaimer
This system is developed for academic and demonstrative purposes and is not intended for medical or safety-critical deployment. The 'Baby vs Non-Baby' model and Cry Detection logic are prototypes and should not be relied upon for actual child safety.
