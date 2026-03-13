# Baby Monitor AI Project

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
   git clone https://github.com/SharanXoX/Baby-Monitor-System
   cd BabyMonitorRepo
   ```

2. **Create a virtual environment (Optional but Recommended):**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use: venv\Scripts\activate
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
