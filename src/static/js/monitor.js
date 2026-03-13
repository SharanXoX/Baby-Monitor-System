// ⚠️ WARNING:
// Status UI must NEVER touch video DOM.
// Violating this will freeze the stream.
// DO NOT TOUCH:
// Real-time stream pipeline.
// Any DOM update here will freeze video.

document.addEventListener('DOMContentLoaded', () => {
    // HARD DOM ISOLATION - Cache once, never re-query
    const streamImg = document.getElementById('remoteVideo');
    const waitingText = document.getElementById('waitingText');

    // Load recent alerts from API
    const alertList = document.getElementById('alert-list');
    if (alertList) {
        fetch('/api/history')
            .then(res => res.json())
            .then(alerts => {
                if (!alerts || alerts.length === 0) {
                    alertList.innerHTML = '<li style="color: #64748b; font-size: 0.9rem;">No alerts yet.</li>';
                    return;
                }
                alertList.innerHTML = alerts.map(a => {
                    const time = a.timestamp || '';
                    const msg = (a.message || '').substring(0, 40);
                    const type = a.type || 'Alert';
                    return `<li style="color: #94a3b8; font-size: 0.85rem; margin-bottom: 0.5rem;"><strong>${type}</strong>: ${msg}${msg.length >= 40 ? '…' : ''} <span style="color: #64748b;">${time}</span></li>`;
                }).join('');
            })
            .catch(() => {
                alertList.innerHTML = '<li style="color: #64748b; font-size: 0.9rem;">Could not load history.</li>';
            });
    }

    // WebSocket connection
    const ws = new WebSocket(`ws://${window.location.host}/ws/camera`);

    // Local state so we can update status from both "status" messages AND from VIDEO_FRAME / MOTION_EVENT
    let remoteState = { motion: false, audio: false, stream: false, vision: 'loading', babyDetected: false };
    let motionResetTimer = null;

    function applyRemoteState() {
        updateRemoteStatus(remoteState);
    }

    ws.onopen = () => {
        console.log("WebSocket OPEN");
        const status = document.getElementById('connection-status');
        if (status) {
            status.innerText = "● ONLINE";
            status.style.color = '#22c55e';
        }
    };

    ws.onclose = () => {
        console.log("WebSocket CLOSED");
        remoteState.stream = false;
        remoteState.vision = 'offline';
        applyRemoteState();
    };

    ws.onerror = (err) => {
        console.error("WebSocket ERROR:", err);
    };

    // SEPARATE MESSAGE HANDLERS - ABSOLUTE ISOLATION
    ws.onmessage = (event) => {
        try {
            const msg = JSON.parse(event.data);

            // FRAME HANDLER - also drive status so panel updates even without "status" messages
            if (msg.type === "VIDEO_FRAME") {
                remoteState.stream = true;
                remoteState.vision = 'active';
                applyRemoteState();
                onFrame(msg.data);
                return;
            }

            // STATUS HANDLER (legacy)
            if (msg.type === "SYSTEM_STATUS") {
                remoteState = { ...remoteState, ...msg.payload };
                applyRemoteState();
                return;
            }

            // MOTION HANDLER - update state and UI
            if (msg.type === "MOTION_EVENT") {
                remoteState.motion = true;
                applyRemoteState();
                flashMotion();
                if (motionResetTimer) clearTimeout(motionResetTimer);
                motionResetTimer = setTimeout(() => {
                    remoteState.motion = false;
                    applyRemoteState();
                    motionResetTimer = null;
                }, 2000);
                return;
            }

            // AUDIO HANDLER - loud sound from Baby Unit
            if (msg.type === "AUDIO_EVENT") {
                remoteState.audio = true;
                applyRemoteState();
                if (window.audioResetTimer) clearTimeout(window.audioResetTimer);
                window.audioResetTimer = setTimeout(() => {
                    remoteState.audio = false;
                    applyRemoteState();
                    window.audioResetTimer = null;
                }, 2000);
                return;
            }

            // BABY DETECTED - ML vision says baby in frame
            if (msg.type === "BABY_DETECTED") {
                remoteState.babyDetected = true;
                if (msg.data && msg.data.p != null) remoteState.babyConfidence = msg.data.p;
                applyRemoteState();
                if (window.babyResetTimer) clearTimeout(window.babyResetTimer);
                window.babyResetTimer = setTimeout(() => {
                    remoteState.babyDetected = false;
                    remoteState.babyConfidence = undefined;
                    applyRemoteState();
                    window.babyResetTimer = null;
                }, 3000);
                return;
            }

            // VISION UPDATE - Backend Inference (STEP 5)
            if (msg.type === "vision_update") {

                console.log("📥 Parent received:", msg);
                updateBabyStatus(msg.babyStatus, msg.confidence);

                // Keep state in sync for other logic if needed
                remoteState.babyDetected = (msg.babyStatus === 'BABY');
                remoteState.babyStatus = msg.babyStatus;
                remoteState.babyConfidence = msg.confidence;
                
                applyRemoteState();
                return;
            }

            // Baby Unit sends type "status" with full state
            if (msg.type === "status") {
                remoteState = { ...remoteState, ...msg.payload };
                applyRemoteState();
                return;
            }

        } catch (e) {
            console.error("Message parse error:", e);
        }
    };

    // DO NOT TOUCH: Video frame renderer
    // No throttling, no checks, no logic - just update
    function onFrame(base64) {
        if (streamImg) {
            streamImg.src = "data:image/jpeg;base64," + base64;
        }
        if (waitingText && waitingText.style.display !== 'none') {
            waitingText.style.display = 'none';
        }
    }
    
    // ISOLATED: Status updater
    function updateStatus(status) {
        const systemDot = document.getElementById('system-dot');
        const motionDot = document.getElementById('motion-dot');
        
        if (systemDot) systemDot.style.backgroundColor = '#22c55e';
        if (motionDot && status.motion) {
            motionDot.style.backgroundColor = '#f43f5e';
        }
    }
    
    // ISOLATED: Motion flash
    function flashMotion() {
        const dot = document.getElementById('motion-dot');
        const text = document.getElementById('motion-status');
        
        if (dot) dot.style.backgroundColor = '#f43f5e';
        if (text) text.innerText = "Motion Detected!";
        
        setTimeout(() => {
            if (dot) dot.style.backgroundColor = '#64748b';
            if (text) text.innerText = "No Motion";
        }, 2000);
    }
    
    // 🎛️ STEP 5: UPDATE UI - map Baby Unit state to actual status elements on this page
    // (Page uses system-dot, stream-dot, motion-dot, audio-dot, vision-dot and *-status spans)
    function updateRemoteStatus(state) {
        if (!state) return;
        // System: active when stream is on
        setStatusDotAndLabel('system-dot', 'system-status', state.stream, 'System Active', 'System Waiting...');
        // Stream
        setStatusDotAndLabel('stream-dot', 'stream-status', state.stream, 'Stream Online', 'Stream Inactive');
        // Motion
        setStatusDotAndLabel('motion-dot', 'motion-status', state.motion, 'Motion Detected!', 'No Motion', true);
        // Audio: three states — loud (red), listening (green), off (gray)
        const audioDotEl = document.getElementById('audio-dot');
        const audioStatusEl = document.getElementById('audio-status');
        if (audioDotEl && audioStatusEl) {
            if (state.audio) {
                audioDotEl.style.backgroundColor = '#f43f5e';
                audioDotEl.style.boxShadow = '0 0 10px #f43f5e';
                audioStatusEl.textContent = 'Loud sound detected!';
                audioStatusEl.style.color = '#f43f5e';
            } else if (state.audioEnabled) {
                audioDotEl.style.backgroundColor = '#22c55e';
                audioDotEl.style.boxShadow = 'none';
                audioStatusEl.textContent = 'Listening...';
                audioStatusEl.style.color = '#22c55e';
            } else {
                audioDotEl.style.backgroundColor = '#64748b';
                audioDotEl.style.boxShadow = 'none';
                audioStatusEl.textContent = 'Audio Levels Normal';
                audioStatusEl.style.color = '#94a3b8';
            }
        }
        // Vision
        const visionActive = state.vision === 'active';
        const visionInactiveText = state.vision === 'loading' ? 'Vision AI Loading...' : 'Vision AI Offline';
        setStatusDotAndLabel('vision-dot', 'vision-status', visionActive, 'Vision AI Active', visionInactiveText);
        // Baby Status is handled exclusively by updateBabyStatus via "vision_update" message
        // No redundant logic here.
    }

    function setStatusDotAndLabel(dotId, labelId, isActive, activeText, inactiveText, isMotion) {
        const dot = document.getElementById(dotId);
        const label = document.getElementById(labelId);
        const color = isActive ? (isMotion ? '#f43f5e' : '#22c55e') : '#64748b';
        const text = isActive ? activeText : inactiveText;
        if (dot) {
            dot.style.backgroundColor = color;
            dot.style.boxShadow = isActive && isMotion ? '0 0 10px #f43f5e' : 'none';
        }
        if (label) {
            label.textContent = text;
            label.style.color = isActive && isMotion ? '#f43f5e' : (isActive ? '#22c55e' : '#94a3b8');
        }
    }
    
    // UI status updates are intentionally isolated from
    // video streaming and motion detection pipelines
    // to prevent real-time stream interruption.
    function updateBabyStatus(status, confidence) {
        const textEl = document.getElementById("baby-status-text");
        const dotEl = document.getElementById("baby-status-dot");

        if (!textEl || !dotEl) {
            console.error("Baby status elements not found");
            return;
        }

        if (status === "BABY") {
            textEl.innerText = `Baby Detected (${confidence}%)`;
            textEl.style.color = "#22c55e";
            dotEl.style.backgroundColor = "#22c55e";
        } else if (status === "NOT BABY") {
            textEl.innerText = `Not Baby (${confidence}%)`;
            textEl.style.color = "#f43f5e";
            dotEl.style.backgroundColor = "#f43f5e";
        } else {
            textEl.innerText = "Baby: —";
            textEl.style.color = "#999";
            dotEl.style.backgroundColor = "#64748b";
        }
    }
});
