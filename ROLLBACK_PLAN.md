# BabyMonitor AI - Emergency Rollback Plan

## Current Status
- Backend fix applied: `await manager.connect(websocket)` bug fixed in main.py
- Server auto-reloaded
- Waiting for user verification

## If Fix Doesn't Work - Minimal Working Implementation

### Step 1: Minimal monitor.js (Parent Unit)
```javascript
document.addEventListener('DOMContentLoaded', () => {
    const videoEl = document.getElementById('remoteVideo');
    const ws = new WebSocket(`ws://${window.location.host}/ws/camera`);
    
    ws.onmessage = (event) => {
        const msg = JSON.parse(event.data);
        if (msg.type === "VIDEO_FRAME" && videoEl) {
            videoEl.src = "data:image/jpeg;base64," + msg.data;
        }
    };
});
```

### Step 2: Minimal camera.js (Baby Unit)
```javascript
document.addEventListener('DOMContentLoaded', () => {
    const video = document.getElementById('webcam');
    const canvas = document.getElementById('motion-canvas');
    const ctx = canvas.getContext('2d');
    const ws = new WebSocket(`ws://${window.location.host}/ws/camera`);
    
    // Start camera button
    document.getElementById('start-cam').addEventListener('click', async () => {
        const stream = await navigator.mediaDevices.getUserMedia({ video: true });
        video.srcObject = stream;
        video.play();
        requestAnimationFrame(sendFrames);
    });
    
    // CORE PIPELINE — DO NOT MODIFY
    function sendFrames() {
        canvas.width = 320;
        canvas.height = 240;
        ctx.drawImage(video, 0, 0, 320, 240);
        
        const dataURL = canvas.toDataURL("image/jpeg", 0.5);
        const base64 = dataURL.split(',')[1];
        
        if (ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({
                type: "VIDEO_FRAME",
                data: base64
            }));
        }
        
        setTimeout(() => requestAnimationFrame(sendFrames), 200); // 5 FPS
    }
});
```

## Decision Point
**USER: Does the current fix work? Please test and confirm before I proceed with rollback.**
