# Baby Image Recognition – How to Test With Your ML Model

Your trained model (`ML/models/model.h5`) classifies images as **baby** vs **not_baby**. The app can run it in the browser (TensorFlow.js) for live camera and for a single-image test.

---

## 1. Convert the model for the browser (one-time)

The app loads the model from `ML/models/tfjs_model/`. You need to export the Keras model to that folder.

From the **Baby_Monitor_App** directory run:

```bash
python ML/scripts/convert_tfjs.py
```

This should create `ML/models/tfjs_model/model.json` and weight files.

- If you see an error about `tensorflow_estimator` or `estimator`, try:
  ```bash
  pip install tensorflow_estimator
  ```
  then run the script again.
- Ensure `tensorflow` and `tensorflowjs` are installed:
  ```bash
  pip install tensorflow tensorflowjs
  ```

---

## 2. Test with a single photo (no camera)

1. Open **Baby Unit** → **Camera** page.
2. Wait until **Vision AI** shows green **Vision AI Active** (model loaded).
3. In **Test baby recognition**, click **Choose file** and pick a photo (baby or not).
4. The result appears below:
   - **Baby detected (XX%)** – model thinks it’s a baby.
   - **Not baby (XX% not baby)** – model thinks it’s not a baby.

Use this to quickly check that the model behaves as expected on still images.

---

## 3. Test with live camera (real baby or photo)

1. On **Baby Unit**, click **Start Camera & Stream** (or use **Simulation** with a video).
2. Point the camera at:
   - A real baby, or  
   - A clear photo/print of a baby on screen.
3. **Baby Unit**: In **System Status**, the **Baby** row should turn green and show **Baby: Detected! (XX%)** when the model sees a baby.
4. **Parent Unit**: Open the Monitor page; the **Baby** row there should also show **Baby: Detected!** and **Recent Alerts** may show a “Baby detected in frame” alert (with cooldown).

The model runs on frames from the live stream every so often, so there may be a short delay before “Baby: Detected!” appears.

---

## 4. Model details (for reference)

- **Input**: 224×224 RGB image, pixel values in `[0, 1]` (same as in training).
- **Output**: One value = P(not_baby). The app treats **baby** when this is **&lt; 0.5** (i.e. P(baby) &gt; 0.5).
- **Training**: MobileNetV2-based binary classifier; classes `baby` (0) and `not_baby` (1).

If you want a different threshold (e.g. only show “Baby” when P(baby) &gt; 0.7), that can be changed in the camera page code where `pBaby >= 0.5` is used.
