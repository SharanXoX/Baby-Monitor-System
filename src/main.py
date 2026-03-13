
from fastapi import FastAPI, Request, Form, Depends, HTTPException, UploadFile, File, Response, WebSocket, WebSocketDisconnect, Body, BackgroundTasks
from typing import List
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn
import database
import alerts
import ml_inference
import json
import base64
import time
from collections import deque
import os
from dotenv import load_dotenv
import smtplib
from email.mime.text import MIMEText
from datetime import datetime
import sqlite3
import threading

# Load environment variables
load_dotenv()

# Twilio Configuration
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE = os.getenv("TWILIO_PHONE")
PARENT_PHONE = os.getenv("PARENT_PHONE")

# Email Configuration
EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASS = os.getenv("EMAIL_PASS")
PARENT_EMAIL = os.getenv("PARENT_EMAIL")

# Alert Cooldown Configuration
ALERT_COOLDOWN = int(os.getenv("ALERT_COOLDOWN", "30"))
last_alert_time = 0
alert_lock = threading.Lock()  # Thread-safe cooldown

# Server uptime tracking
server_start_time = time.time()

# Alert system constants (DO NOT MODIFY)
CONFIDENCE_THRESHOLD = 0.35
CONFIDENCE_MARGIN = 0.05
MIN_ALERT_CONFIDENCE = CONFIDENCE_THRESHOLD + CONFIDENCE_MARGIN  # 0.40

app = FastAPI()

# Initialize DB
database.init_db()


# Initialize ML Model
ml_inference.init_model("../models/model.keras")

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")


# Templates
templates = Jinja2Templates(directory="templates")

# Dependency for Mock Authentication
def check_auth(request: Request):
    token = request.cookies.get("auth_token")
    if token != "secret_parent_token":
        return False
    return True

# ============================================================
# NOTIFICATION FUNCTIONS
# ============================================================

def send_sms_alert(confidence: int, alert_id: str):
    """Send SMS alert via Twilio (truly non-blocking, isolated error handling)"""
    try:
        if not all([TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE, PARENT_PHONE]):
            print(f"⚠️ SMS [{alert_id}]: Twilio credentials not configured")
            return
            
        from twilio.rest import Client
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        
        message = client.messages.create(
            body=f"🚨 Baby Cry Detected!\nAlert ID: {alert_id}\nConfidence: {confidence}%\nCheck Live: http://localhost:8080/monitor",
            from_=TWILIO_PHONE,
            to=PARENT_PHONE
        )
        
        print(f"✅ SMS SENT [{alert_id}]: {message.sid}")
        return True
        
    except Exception as e:
        print(f"❌ SMS ERROR [{alert_id}]: {e}")
        return False

def send_email_alert(confidence: int, alert_id: str):
    """Send email alert via Gmail SMTP (truly non-blocking, isolated error handling)"""
    try:
        if not all([EMAIL_USER, EMAIL_PASS, PARENT_EMAIL]):
            print(f"⚠️ EMAIL [{alert_id}]: Gmail credentials not configured")
            return
            
        body = f"""
🚨 Baby Cry Detected!

Alert ID: {alert_id}
Confidence: {confidence}%
Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Watch Live:
http://localhost:8080/monitor

This is an automated alert from your BabyMonitor AI system.
        """
        
        msg = MIMEText(body)
        msg["Subject"] = f"🚨 Baby Monitor Alert - Cry Detected [{alert_id}]"
        msg["From"] = EMAIL_USER
        msg["To"] = PARENT_EMAIL
        
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL_USER, EMAIL_PASS)
            server.send_message(msg)
        
        print(f"✅ EMAIL SENT [{alert_id}]")
        return True
        
    except Exception as e:
        print(f"❌ EMAIL ERROR [{alert_id}]: {e}")
        return False

# ============================================================
# SAFE SQLite LOGGING FOR ALERTS
# ============================================================

def log_alert_to_db(alert_id: str, audio_level: float, confidence: float):
    """Thread-safe SQLite alert logging with error isolation"""
    try:
        conn = sqlite3.connect("alerts.db", check_same_thread=False)
        c = conn.cursor()
        
        # Ensure alerts table exists with proper schema
        c.execute('''CREATE TABLE IF NOT EXISTS alerts 
                     (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                      alert_id TEXT,
                      timestamp TEXT, 
                      audio_level REAL,
                      confidence REAL)''')
        
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        c.execute(
            "INSERT INTO alerts (alert_id, timestamp, audio_level, confidence) VALUES (?, ?, ?, ?)",
            (alert_id, timestamp, audio_level, confidence)
        )
        conn.commit()
        conn.close()
        
        print(f"✅ DB LOGGED [{alert_id}]")
        return True
        
    except Exception as e:
        print(f"❌ DB ERROR [{alert_id}]: {e}")
        return False

# --- WebSocket Manager for Video Streaming ---
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
    
    def get_connection_count(self) -> int:
        """Get active WebSocket connection count"""
        return len(self.active_connections)

    async def broadcast(self, message: str):
        # Broadcast the frame (base64 text) to all
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception:
                pass

    async def broadcast_json(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                pass
    
    async def broadcast_to_parents(self, message: dict):
        # Strict typed broadcast
        import json
        await self.broadcast(json.dumps(message))

manager = ConnectionManager()

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    if check_auth(request):
        return RedirectResponse(url="/dashboard")
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login")
async def login(response: Response, username: str = Form(...), password: str = Form(...)):
    # Authenticate against Database
    if database.verify_user(username, password):
        resp = RedirectResponse(url="/dashboard", status_code=303)
        # In a real app, use a secure, signed JWT token here
        resp.set_cookie(key="auth_token", value="secret_parent_token", httponly=True)
        return resp
    else:
        return RedirectResponse(url="/?error=Invalid Credentials", status_code=303)

@app.get("/logout")
async def logout():
    response = RedirectResponse(url="/")
    response.delete_cookie("auth_token", path="/")
    return response

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    """
    Main Menu to choose functionality
    """
    if not check_auth(request):
        return RedirectResponse(url="/")
    return templates.TemplateResponse("menu.html", {"request": request})

@app.get("/camera", response_class=HTMLResponse)
async def camera_page(request: Request):
    """
    The Baby Unit Interface
    """
    if not check_auth(request):
        return RedirectResponse(url="/")
    return templates.TemplateResponse("camera.html", {"request": request})

@app.get("/monitor", response_class=HTMLResponse)
async def monitor_page(request: Request):
    """
    The Parent Monitor Interface
    """
    if not check_auth(request):
        return RedirectResponse(url="/")
    return templates.TemplateResponse("monitor.html", {"request": request})

# --- WebSocket Endpoints ---

@app.websocket("/ws/camera")
async def websocket_camera_endpoint(websocket: WebSocket):
    await manager.connect(websocket)

    # --- Temporal Smoothing Buffer ---
    prediction_buffer = deque(maxlen=7)
    last_sent_status = None
    last_sent_time = 0
    COOLDOWN_SECONDS = 0.5 

    try:
        while True:
            # Receive raw text message (JSON)
            msg_text = await websocket.receive_text()
            
            # Broadcast immediately so Parent Unit sees video (Low Latency)
            await manager.broadcast(msg_text)
            
            # --- Backend Inference ---
            try:
                msg_data = json.loads(msg_text)
                if msg_data.get("type") == "VIDEO_FRAME":
                    # Extract base64
                    b64_str = msg_data.get("data")
                    if b64_str:
                        # Decode
                        image_bytes = base64.b64decode(b64_str)
                        
                        # Run Inference
                        result = ml_inference.predict_baby(image_bytes)
                        
                        # Temporal Smoothing Logic
                        if result and result.get("babyStatus") != "MODEL_LOADING":
                            prediction_buffer.append(result["babyStatus"])
                            
                            # Majority Vote
                            baby_votes = prediction_buffer.count("BABY")
                            not_baby_votes = prediction_buffer.count("NOT BABY")
                            
                            stable_status = "BABY" if baby_votes > not_baby_votes else "NOT BABY"
                            
                            # Send update ONLY if status changed AND cooldown elapsed
                            current_time = time.time()
                            
                            # The requirement was: stable_status != last_sent_status AND current_time - last_sent_time > COOLDOWN_SECONDS
                            # This means effectively we wait for stability AND cooldown.
                            # However, to ensure user gets *any* update initially, check if last_sent_status is None
                            if (last_sent_status is None) or \
                               (stable_status != last_sent_status and (current_time - last_sent_time > COOLDOWN_SECONDS)):
                                
                                last_sent_status = stable_status
                                last_sent_time = current_time
                                
                                print(f"Stable classification: {stable_status}")
                                
                                # Send result back
                                response_payload = {
                                    "type": "vision_update",
                                    "babyStatus": stable_status,
                                    "confidence": result["confidence"]
                                }
                                # Broadcast to all (Monitor + Camera need to know)
                                await manager.broadcast_json(response_payload)
                            
            except Exception as e:
                # Non-blocking error logging
                print(f"Backend Inference Error: {e}")
                pass
                            
            except Exception as e:
                # Non-blocking error logging
                print(f"Backend Inference Error: {e}")
                pass

    except:
        manager.disconnect(websocket)

@app.websocket("/ws/monitor")
async def websocket_monitor_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)

@app.post("/api/alert")
async def trigger_alert(data: dict = Body(...), background_tasks: BackgroundTasks = None):
    global last_alert_time
    
    # Data expected: {"type": "audio", "message": "...", "confidence": 0.85, "babyStatus": "BABY"}
    alert_type = data.get("type", "General")
    msg = data.get("message", "Alert triggered")
    confidence = data.get("confidence", 1.0)
    baby_status = data.get("babyStatus", "")
    
    print(f"Server received ALERT: {alert_type} - {msg} (Confidence: {confidence})")
    
    # Log to DB (legacy system)
    database.log_alert(alert_type, msg, confidence)
    
    # Send Notification (legacy system)
    alerts.send_alert(msg, alert_type)
    
    # ============================================================
    # PRODUCTION-GRADE ALERT SYSTEM WITH STRICT VALIDATION
    # ============================================================
    
    # STRICT TRIGGER CONDITION VALIDATION
    # Only trigger if: type == "audio" AND babyStatus == "BABY"
    if alert_type != "audio":
        return {"status": "success", "logged": True, "alert_sent": False, "reason": "Not audio alert"}
    
    if baby_status != "BABY":
        return {"status": "success", "logged": True, "alert_sent": False, "reason": "Baby not detected"}
    
    # Convert confidence to 0-1 range if provided as percentage
    confidence_normalized = confidence if confidence <= 1.0 else confidence / 100.0
    
    # CONFIDENCE SAFETY CHECK
    # Enforce stable predictions only: confidence >= (0.35 + 0.05) = 0.40
    if confidence_normalized < MIN_ALERT_CONFIDENCE:
        print(f"⚠️ Confidence {confidence_normalized:.2f} below threshold {MIN_ALERT_CONFIDENCE:.2f} - Alert rejected")
        return {"status": "success", "logged": True, "alert_sent": False, "reason": "Confidence too low"}
    
    # RACE-SAFE COOLDOWN CHECK
    current_time = time.time()
    
    with alert_lock:
        # Check cooldown
        time_since_last = current_time - last_alert_time
        
        if time_since_last < ALERT_COOLDOWN:
            remaining = int(ALERT_COOLDOWN - time_since_last)
            print(f"⏳ Cooldown active - {remaining} seconds remaining")
            return {"status": "success", "logged": True, "alert_sent": False, "reason": f"Cooldown {remaining}s"}
        
        # Update cooldown immediately to prevent race conditions
        last_alert_time = current_time
    
    # GENERATE UNIQUE ALERT ID
    alert_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Convert to percentage for display
    confidence_pct = int(confidence_normalized * 100)
    
    print(f"🚨 ALERT TRIGGERED [ID: {alert_id}]")
    print(f"   Type: {alert_type}")
    print(f"   Baby Status: {baby_status}")
    print(f"   Confidence: {confidence_pct}%")
    
    # TRUE NON-BLOCKING EXECUTION
    # Use BackgroundTasks to run alerts without blocking response
    if background_tasks:
        background_tasks.add_task(send_sms_alert, confidence_pct, alert_id)
        background_tasks.add_task(send_email_alert, confidence_pct, alert_id)
        background_tasks.add_task(log_alert_to_db, alert_id, 1.0, confidence_normalized)
    
    return {
        "status": "success", 
        "logged": True, 
        "alert_sent": True,
        "alert_id": alert_id,
        "confidence": confidence_pct
    }

@app.get("/health")
async def health_check():
    """Health check endpoint for production monitoring"""
    try:
        uptime = time.time() - server_start_time
        
        # Check if model is loaded
        model_loaded = ml_inference.model is not None
        
        return JSONResponse(
            status_code=200,
            content={
                "server": "running",
                "model_loaded": model_loaded,
                "websocket_clients": manager.get_connection_count(),
                "uptime_seconds": int(uptime),
                "uptime_formatted": f"{int(uptime // 3600)}h {int((uptime % 3600) // 60)}m {int(uptime % 60)}s",
                "alert_cooldown": ALERT_COOLDOWN,
                "confidence_threshold": CONFIDENCE_THRESHOLD,
                "confidence_margin": CONFIDENCE_MARGIN
            }
        )
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"server": "error", "message": str(e)}
        )

@app.get("/api/history")
async def get_history():
    return database.get_recent_alerts(20)


@app.post("/api/predict-baby")
async def predict_baby(file: UploadFile = File(...)):
    """Run baby vs not_baby on an uploaded image. Uses your ML/models/model.h5."""
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Upload an image file (e.g. JPEG, PNG).")
    try:
        contents = await file.read()
        from baby_model import predict_image
        result = predict_image(contents)
        return result
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail="Baby model (model.h5) not found. Add it to ML/models/.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    # reload=False avoids PermissionError on Windows with multiprocessing
    # host 0.0.0.0 = listen on all interfaces; open in browser via http://localhost:8080
    print("Open in browser: http://localhost:8080")
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=False)
