# Baby Monitor Project - Demo & Presentation Guide

## 1. Setup Preparation (Before the Review)
For the best impact, demonstrate the system using **two separate views**.

### Option A: Single Laptop (Split Screen) - **Recommended for Projectors**
1.  Open the browser.
2.  Open **Tab 1**: `http://localhost:8080/camera` (Baby Unit).
3.  Open **Tab 2**: `http://localhost:8080/monitor` (Parent Unit).
4.  Drag Tab 2 out to a new window and place them **side-by-side**.
    *   *Left Side*: Baby Unit (Sender)
    *   *Right Side*: Parent Unit (Receiver)

### Option B: Laptop + Phone (Real Scenario)
1.  Connect both Laptop and Phone to the **same Wi-Fi**.
2.  Find your Laptop's IP address (Run `ipconfig` in terminal, look for `IPv4 Address`, e.g., `192.168.1.5`).
3.  **Laptop**: Open `http://localhost:8080/monitor`.
4.  **Phone**: Open Chrome and go to `http://192.168.1.5:8080/camera`.
    *   *Note*: You might need to allow port 8080 in Windows Firewall.
    *   *Effect*: This looks very professional as it shows real remote streaming.

---

## 2. The Presentation Script (Step-by-Step)

### Phase 1: Introduction & Architecture
*   **Say**: "This system is designed using a **Dual-Unit Architecture**. We have the 'Baby Unit' which acts as an Intelligent Edge Device, and the 'Parent Unit' for monitoring."
*   **Highlight**: "Unlike traditional monitors that just stream everything, this system uses **Edge AI (TensorFlow.js)** to process audio *locally* on the device. This ensures privacy and reduces server load."

### Phase 2: live Demonstration (Motion)
*   **Action**: Wave your hand in front of the Camera (Baby Unit).
*   **Observation**: Point to the **Red "Motion Detected"** indicator on the Baby Unit.
*   **Observation**: Point to the **Parent Unit screen**. Show that the video updates in real-time (via WebSockets) and the motion status is reflected.
*   **Highlight**: "We implemented a **Temporal Persistence Window**. Notice how the motion indicator stays massive and red for 2 seconds? This prevents the flickering often seen in frame-by-frame detection."

### Phase 3: AI Audio Intelligence (The "Wow" Factor)
*   **Step A: False Positive Test**
    *   **Action**: Clap your hands or speak loudly near the mic.
    *   **Observation**: The indicator turns **Amber/Yellow** ("Noise Detected").
    *   **Say**: "The system detects loud noises but correct identifies them as 'Chatter' or 'Noise', so it *won't* spam the parent with false alarms."

*   **Step B: The Cry Test**
    *   **Action**: Play a **Baby Cry Sound Effect** on your phone (YouTube: "Baby crying sound effect").
    *   **Observation**: The indicator turns **RED** ("BABY CRY DETECTED").
    *   **Observation**: Show the **Confidence Score** (e.g., "98%").
    *   **Observation**: **Parent Unit** receives the alert in the "Recent Alerts" history list instantly.

### Phase 4: Multi-Modal Vision AI (The "Safety Check")
*   **Concept**: "We don't just rely on audio. We fuse it with Vision AI."
*   **Step A: Vision Detection**
    *   **Observation**: Show the "Vision AI" indicator on the Baby Unit.
    *   **Action**: Point the camera at a baby (or a photo of a baby).
    *   **Result**: Indicator turns **GREEN** ("Baby Detected: 98%").
*   **Step B: The Fusion Test (Reducing False Alarms)**
    *   **Action**: Cover the camera (No Baby) but play the Cry Sound.
    *   **Result**: The Audio status detects "Cry", but the **Alert is BLOCKED**.
    *   **Say**: "Notice the log: 'Cry detected but Baby not visible.' This prevents false alarms from TV noises or pets."
    *   **Action**: Uncover camera (Baby Visible) + Play Cry.
    *   **Result**: **Alert SENT**.
*   **Highlight**: "This Multi-Modal Fusion ensures we only bug the parents when it truly matters."

### Phase 5: Database & Tech Stack
*   **Action**: Refresh the Parent Unit page.
*   **Observation**: "The alerts persist even after refresh because they are stored in a **SQLite Database**."
*   **Say**: "We use **FastAPI** for the backend to handle high-concurrency WebSockets, and **Vanilla JS** for a lightweight frontend."

---

## 3. Potential Viva Questions & Answers

**Q: Why do you run AI on the Client (Browser) instead of the Server?**
*   **A**: "Latency and Privacy. By processing audio on the device, we don't need to upload continuous audio to the server, which saves bandwidth. We only send data when an alert is triggered."

**Q: What happens if the internet goes down?**
*   **A**: "The Baby Unit will continue to monitor locally. We added a heartbeat check on the Parent Unit; if the stream stops receiving frames for 5 seconds, it visually warns the parent that the unit is offline."

**Q: How did you handle background noise?**
*   **A**: "We use two layers: First, an **RMS Gate** (Volume Threshold) ignores silence to save CPU. Second, the **YAMNet Model** gives us a classification. We explicitly filter out 'Speech' and 'Silence' classes."
