

document.addEventListener('DOMContentLoaded', () => {
    const video = document.getElementById('webcam');
    const OPTIMAL_THRESHOLD = 0.35; // Optimal decision threshold from training
    const canvas = document.getElementById('motion-canvas');
    const ctx = canvas.getContext('2d', { willReadFrequently: true });



    // UI Elements
    const startCamBtn = document.getElementById('start-cam');
    const simUpload = document.getElementById('sim-upload');
    const liveIndicator = document.getElementById('live-indicator');

    // Status Dots
    const systemDot = document.getElementById('system-dot');
    const motionDot = document.getElementById('motion-dot');
    const systemStatus = document.getElementById('system-status');
    const motionStatus = document.getElementById('motion-status');
    const audioDot = document.getElementById('audio-dot');
    const audioStatus = document.getElementById('audio-status');
    const visionDot = document.getElementById('vision-dot');
    const visionStatus = document.getElementById('vision-status');
    const babyDot = document.getElementById('baby-dot');
    const babyStatus = document.getElementById('baby-status');
    const enableAudioBtn = document.getElementById('enable-audio');
    const babyTestUpload = document.getElementById('baby-test-upload');
    const babyTestResult = document.getElementById('baby-test-result');

    // State
    let isMonitoring = false;
    let previousFrame = null;
    let lastBabyAlertSent = 0;

    const BABY_ALERT_COOLDOWN_MS = 8000;
    let audioContext = null;
    let audioAnalyser = null;
    let audioStream = null;
    let audioCheckInterval = null;
    let audioAlertTimeout = null;
    let lastAudioAlertSent = 0;
    const AUDIO_ALERT_COOLDOWN_MS = 5000;

    // 🧩 STEP 1: STABLE STATUS STATE (Single Source of Truth)
    const systemState = {
        motion: false,
        audio: false,
        audioEnabled: false,
        stream: true,
        vision: "loading",
        babyDetected: false,
        faceDetected: false,
        faceClassification: null, // "baby" or "not_baby"
        babyStatus: null, // "BABY" or "NOT BABY"
        babyConfidence: null, // 0-1 range
        babyHistory: [] // LAST 5 PREDICTIONS (Step 3)
    };

    // NOTE: TFJS and BlazeFace Removed. Using Backend Inference.


    // 🧠 STEP 2: MOTION DEBOUNCE (Anti-Flicker)
    let motionTimeout = null;

    // --- Start camera + stream (used by both button and auto-start) ---
    async function startCameraAndStream() {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ video: true });
            video.srcObject = stream;
            video.play();
            activateSystem();
            // Auto-enable mic after a short delay so everything runs in one go (one camera prompt, then one mic prompt)
            setTimeout(() => {
                if (enableAudioBtn && !audioStream) enableAudioBtn.click();
            }, 800);
            return true;
        } catch (err) {
            console.error(err);
            if (liveIndicator) { liveIndicator.innerText = '● Allow camera to start'; liveIndicator.style.color = '#f43f5e'; }
            if (startCamBtn) { startCamBtn.disabled = false; startCamBtn.textContent = 'Start Camera & Stream'; }
            return false;
        }
    }

    // --- 1. Camera Handling (button + auto-start) ---
    if (startCamBtn) startCamBtn.addEventListener('click', () => startCameraAndStream());

    // Auto-start camera and stream on page load (one-click experience; user only allows camera/mic when prompted)
    setTimeout(() => {
        if (!isMonitoring && startCamBtn && !video.srcObject) startCameraAndStream();
    }, 200);

    // --- 2. Simulation Handling ---
    simUpload.addEventListener('change', (e) => {
        const file = e.target.files[0];
        if (file) {
            const url = URL.createObjectURL(file);
            video.srcObject = null;
            video.src = url;
            video.loop = true;
            video.play();
            activateSystem();
        }
    });

    // --- Test baby recognition with a single image (Server API only) ---
    if (babyTestUpload) babyTestUpload.addEventListener('change', async (e) => {
        const file = e.target.files[0];
        if (!file) return;
        if (!babyTestResult) return;
        babyTestResult.innerHTML = '<span style="color:#94a3b8;">Checking…</span>';

        const showResult = (isBaby, pct) => {
            babyTestResult.innerHTML = isBaby
                ? '<span style="color:#22c55e;">Baby detected (' + Math.round(pct) + '%)</span>'
                : '<span style="color:#94a3b8;">Not baby (' + Math.round(100 - pct) + '% not baby)</span>';
        };

        try {
            const form = new FormData();
            form.append('file', file);
            const res = await fetch('/api/predict-baby', { method: 'POST', body: form });
            const data = await res.json().catch(() => ({}));
            if (!res.ok) {
                babyTestResult.innerHTML = '<span style="color:#f43f5e;">' + (data.detail || res.statusText || 'Server error') + '</span>';
                e.target.value = '';
                return;
            }
            const pBaby = data.confidence;
            const isBaby = data.babyStatus === 'BABY';
            showResult(isBaby, pBaby);
        } catch (err) {
            babyTestResult.textContent = 'Error: ' + (err.message || 'request failed');
        }
        e.target.value = '';
    });

    // --- 3. Enable Audio Mic ---
    if (enableAudioBtn) enableAudioBtn.addEventListener('click', async () => {
        if (audioStream) {
            stopAudioMonitoring();
            return;
        }
        try {
            audioStream = await navigator.mediaDevices.getUserMedia({ audio: true });
            audioContext = new (window.AudioContext || window.webkitAudioContext)();
            audioAnalyser = audioContext.createAnalyser();
            audioAnalyser.fftSize = 256;
            audioAnalyser.smoothingTimeConstant = 0.8;
            const source = audioContext.createMediaStreamSource(audioStream);
            source.connect(audioAnalyser);

            enableAudioBtn.textContent = 'Disable Audio Mic';
            enableAudioBtn.classList.remove('btn-secondary');
            enableAudioBtn.classList.add('btn-primary');
            if (audioDot) audioDot.style.backgroundColor = '#22c55e';
            if (audioStatus) audioStatus.innerText = 'Listening...';

            systemState.audioEnabled = true;
            sendStatus();
            setTimeout(sendStatus, 300);
            setTimeout(sendStatus, 1000);

            const dataArray = new Uint8Array(audioAnalyser.frequencyBinCount);
            const AUDIO_THRESHOLD = 60;
            const AUDIO_CHECK_MS = 200;

            audioCheckInterval = setInterval(() => {
                if (!audioAnalyser) return;
                audioAnalyser.getByteFrequencyData(dataArray);
                const average = dataArray.reduce((a, b) => a + b, 0) / dataArray.length;
                if (average >= AUDIO_THRESHOLD) {
                    setAudioAlert(true);
                    if (ws.readyState === WebSocket.OPEN) {
                        ws.send(JSON.stringify({ type: 'AUDIO_EVENT', data: { level: average, ts: Date.now() } }));
                        
                        // STEP 4: SAFETY MULTI-MODAL FUSION
                        // Alert should trigger ONLY when: (Cry Detected) AND (Baby Present)
                        if (systemState.babyDetected) {
                            const now = Date.now();
                            if (now - lastAudioAlertSent >= AUDIO_ALERT_COOLDOWN_MS) {
                                lastAudioAlertSent = now;
                                fetch('/api/alert', {
                                    method: 'POST',
                                    headers: { 'Content-Type': 'application/json' },
                                    body: JSON.stringify({
                                        type: 'audio',
                                        message: 'Loud sound detected nearby (Baby visible)',
                                        confidence: Math.min(1, average / 150)
                                    })
                                }).catch(() => {});
                            }
                        } else {
                            console.log("Ignored — no baby visible");
                        }
                    }
                } else {
                    setAudioAlert(false);
                }
            }, AUDIO_CHECK_MS);
        } catch (err) {
            console.error('Microphone access failed:', err);
            if (audioStatus) audioStatus.innerText = 'Mic denied – click Enable to retry';
            if (enableAudioBtn) { enableAudioBtn.textContent = 'Enable Audio Mic'; enableAudioBtn.classList.add('btn-secondary'); enableAudioBtn.classList.remove('btn-primary'); }
        }
    });

    function setAudioAlert(active) {
        if (systemState.audio === active) return;
        systemState.audio = active;
        sendStatus();
        if (audioDot) audioDot.style.backgroundColor = active ? '#f43f5e' : '#22c55e';
        if (audioStatus) audioStatus.innerText = active ? 'Loud sound detected!' : 'Audio Levels Normal';
        if (audioStatus) audioStatus.style.color = active ? '#f43f5e' : '#94a3b8';
    }

    function stopAudioMonitoring() {
        if (audioCheckInterval) {
            clearInterval(audioCheckInterval);
            audioCheckInterval = null;
        }
        if (audioAlertTimeout) {
            clearTimeout(audioAlertTimeout);
            audioAlertTimeout = null;
        }
        if (audioStream) {
            audioStream.getTracks().forEach(t => t.stop());
            audioStream = null;
        }
        if (audioContext) {
            audioContext.close().catch(() => {});
            audioContext = null;
        }
        audioAnalyser = null;
        systemState.audio = false;
        systemState.audioEnabled = false;
        sendStatus();
        enableAudioBtn.textContent = 'Enable Audio Mic';
        enableAudioBtn.classList.add('btn-secondary');
        enableAudioBtn.classList.remove('btn-primary');
        if (audioDot) audioDot.style.backgroundColor = '#64748b';
        if (audioStatus) {
            audioStatus.innerText = 'Audio Levels Normal';
            audioStatus.style.color = '#94a3b8';
        }
    }

    function activateSystem() {
        startCamBtn.disabled = true;
        isMonitoring = true;
        systemDot.style.backgroundColor = '#22c55e';
        systemStatus.innerText = "System Active";
        liveIndicator.innerText = "● LIVE";
        liveIndicator.style.color = 'red';

        requestAnimationFrame(processVideoFrame);
    }

    // --- WebSocket Streaming ---
    let ws = new WebSocket(`ws://${window.location.host}/ws/camera`);
    const streamDot = document.getElementById('stream-dot');
    const streamStatus = document.getElementById('stream-status');
    let lastFrameSent = 0;
    const FRAME_INTERVAL = 200; // 5 FPS (Stability First)

    ws.onopen = () => {
        streamDot.style.backgroundColor = '#22c55e';
        streamStatus.innerText = "Stream Online";
        systemState.stream = true;
        systemState.vision = "active";
        if (visionDot) visionDot.style.backgroundColor = '#22c55e';
        if (visionStatus) { visionStatus.innerText = "Vision AI Active"; visionStatus.style.color = '#22c55e'; }
        sendStatus();
        console.log("Baby Unit WebSocket OPEN");
    };

    ws.onmessage = (event) => {
        try {
            const msg = JSON.parse(event.data);
            if (msg.type === "vision_update") {
                // Backend sent vision results
                updateBabyStatus(msg.babyStatus, msg.confidence);
                
                // Update internal state
                systemState.babyStatus = msg.babyStatus;
                systemState.babyConfidence = msg.confidence;
                systemState.babyDetected = (msg.babyStatus === 'BABY');
                
                // Reflect in UI
                 if (babyDot) babyDot.style.backgroundColor = (msg.babyStatus === 'BABY') ? '#22c55e' : '#f43f5e';
            }
        } catch(e) {}
    };

    function updateBabyStatus(status, confidence) {
        if (!babyStatus) return;
        if (status === "BABY") {
            babyStatus.innerText = `Baby: Detected! (${confidence}%)`;
            babyStatus.style.color = '#22c55e';
        } else if (status === "NOT BABY") {
            babyStatus.innerText = `Not Baby (${confidence}%)`;
            babyStatus.style.color = '#f43f5e';
        } else {
             babyStatus.innerText = 'Vision AI: ' + status;
             babyStatus.style.color = '#fbbf24';
        }
    }

    ws.onclose = () => {
        streamDot.style.backgroundColor = '#f43f5e';
        streamStatus.innerText = "Stream Disconnected";
        systemState.stream = false;
        systemState.vision = "offline";
        if (visionDot) visionDot.style.backgroundColor = '#64748b';
        if (visionStatus) { visionStatus.innerText = "Vision AI Offline"; visionStatus.style.color = '#94a3b8'; }
        sendStatus();
        console.log("Baby Unit WebSocket CLOSED");
    };

    // DO NOT TOUCH: Frame sender
    // Strict throttle, strict backpressure
    function sendFrameThrottled(frameBase64) {
        const now = Date.now();

        if (now - lastFrameSent < FRAME_INTERVAL) return;
        if (ws.readyState !== WebSocket.OPEN) return;
        if (ws.bufferedAmount > 64000) {
            console.warn("Network congestion - Dropping frame");
            return; 
        }

        ws.send(JSON.stringify({
            type: "VIDEO_FRAME",
            data: frameBase64
        }));

        lastFrameSent = now;
    }

    // CORE PIPELINE — DO NOT MODIFY
    // Motion Detection \u0026 Frame Streaming Loop
    function processVideoFrame() {
        if (!isMonitoring || video.paused || video.ended) {
            requestAnimationFrame(processVideoFrame);
            return;
        }

        // Setup Canvas size to match video (Downscale)
        if (canvas.width !== 320) { 
            canvas.width = 320;
            canvas.height = 240;
        }

        ctx.drawImage(video, 0, 0, 320, 240);
        
        // Send frame (throttled)
        const dataURL = canvas.toDataURL("image/jpeg", 0.3); 
        const base64Data = dataURL.split(',')[1];
        sendFrameThrottled(base64Data);

        // Motion detection
        const frame = ctx.getImageData(0, 0, 320, 240);
        const length = frame.data.length;

        if (previousFrame) {
            let diff = 0;
            const threshold = 50; 

            for (let i = 0; i < length; i += 16) {
                const rDiff = Math.abs(frame.data[i] - previousFrame.data[i]);
                const gDiff = Math.abs(frame.data[i + 1] - previousFrame.data[i + 1]);
                const bDiff = Math.abs(frame.data[i + 2] - previousFrame.data[i + 2]);

                if (rDiff + gDiff + bDiff > threshold) {
                    diff++;
                }
            }

            if (diff > 500) {
                 // Motion detected - emit with debounce
                 setMotionDetected();
                 
                 // Emit motion event (separate from status)
                 if (ws.readyState === WebSocket.OPEN) {
                    ws.send(JSON.stringify({
                        type: "MOTION_EVENT",
                        data: { ts: Date.now() }
                    }));
                 }
            }
        }

        previousFrame = frame;



        requestAnimationFrame(processVideoFrame);
    }

    // 🧠 STEP 2: MOTION DEBOUNCE HANDLER (Anti-Flicker)
    // Motion stays ON for 2 seconds minimum
    function setMotionDetected() {
        systemState.motion = true;
        sendStatus();
        
        // Update local UI
        motionDot.style.backgroundColor = '#f43f5e';
        motionDot.style.boxShadow = '0 0 10px #f43f5e';
        motionStatus.innerText = "Motion Detected!";
        motionStatus.style.color = '#f43f5e';
        
        clearTimeout(motionTimeout);
        motionTimeout = setTimeout(() => {
            systemState.motion = false;
            sendStatus();
            
            // Update local UI
            motionDot.style.backgroundColor = '#64748b';
            motionDot.style.boxShadow = 'none';
            motionStatus.innerText = "No Motion";
            motionStatus.style.color = '#94a3b8';
        }, 2000);
    }
    
    // 📤 STEP 3: EMIT STATUS EVENTS ONLY
    // 🚫 Do NOT send frames here
    // 🚫 Do NOT touch DOM here
    function sendStatus() {
        if (ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({
                type: "status",
                payload: systemState
            }));
        }
    }



    // Start face detection immediately (it will wait for models and video internally)
    startFaceDetection();

    // UI status updates are intentionally isolated from
    // video streaming and motion detection pipelines
    // to prevent real-time stream interruption.
});
