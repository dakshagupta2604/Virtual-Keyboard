# Virtual Keyboard ⌨️✋

Type on an on-screen QWERTY keyboard using nothing but hand gestures,
tracked live from your webcam. Point your index finger at a key to hover
it, then pinch your thumb and index finger together to "press" it — all
rendered in a dark-themed OpenCV interface.

Built on the modern **MediaPipe Tasks API**
(`mediapipe.tasks.python.vision.HandLandmarker`) — the legacy
`mp.solutions.hands` API is not used anywhere in this project.

---

## Features

- Full on-screen QWERTY keyboard (number row, letters, Space, Enter,
  Backspace, Shift, Caps Lock)
- Real-time single-hand tracking with 21-point landmark skeleton overlay
- Index fingertip cursor with hover highlighting
- Pinch gesture (thumb tip + index tip) to click keys
- Live typed-text output panel (supports Backspace and multi-line Enter)
- Audio click feedback (non-blocking, played on a background thread)
- FPS counter and cursor-position HUD
- Cursor smoothing (EMA filter) to eliminate jitter
- Click debouncing/cooldown to prevent accidental repeat presses
- Clean shutdown via `q`, `Esc`, or closing the window

---

## Project Structure

```
Virtual-Keyboard/
│
├── virtual_keyboard.py   # Main application entry point / event loop
├── config.py             # All tunable parameters
├── keyboard_layout.py    # QWERTY layout definition + pixel geometry
├── hand_tracker.py       # MediaPipe Tasks HandLandmarker wrapper
├── gesture_detector.py   # Pinch detection, smoothing, debouncing
├── keyboard_ui.py        # OpenCV dark-theme rendering
├── camera.py             # Webcam capture wrapper
├── utils.py               # FPS counter, distance helper, sound player
├── download_model.py     # Downloads hand_landmarker.task
├── requirements.txt
├── README.md
│
├── models/
│   └── hand_landmarker.task   # Downloaded automatically (not in git)
│
└── assets/
    └── click.wav          # Click sound effect
```

---

## Requirements

- **Python 3.11**
- Windows 11 (also works on Linux/macOS with a webcam, but this project
  is verified for Windows 11 compatibility)
- A working webcam
- Internet connection **only** for the one-time model download

---

## Installation

1. **Clone or copy this project folder** to your machine.

2. **Create and activate a virtual environment** (recommended):

   ```powershell
   python -m venv venv
   venv\Scripts\activate
   ```

3. **Install dependencies:**

   ```powershell
   pip install -r requirements.txt
   ```

   `requirements.txt` contains:

   ```
   mediapipe==0.10.35
   opencv-python==4.10.0.84
   numpy>=1.24,<2.0
   playsound==1.3.0
   ```

---

## Model Download

The app uses Google's pre-trained **HandLandmarker** model
(`hand_landmarker.task`, float16 variant).

You can download it ahead of time:

```powershell
python download_model.py
```

This saves the model to `models/hand_landmarker.task`. If the file
already exists, the script skips downloading and exits immediately —
safe to run any number of times.

> `virtual_keyboard.py` also calls `download_model()` automatically on
> startup, so if you skip this step, the first launch will fetch it for
> you (as long as you have an internet connection at that time). After
> that first download, **no internet connection is required** to run the
> app.

---

## Running

```powershell
python virtual_keyboard.py
```

A window titled **"Virtual Keyboard"** will open showing your webcam
feed with the on-screen keyboard overlaid.

---

## Controls

| Gesture / Key                          | Action                          |
|-----------------------------------------|----------------------------------|
| Move index finger over a key            | Hover / highlight that key      |
| Pinch (touch thumb tip + index tip)     | "Click" the hovered key         |
| Pinch on `SHIFT`                        | Toggle Shift for the next letter|
| Pinch on `CAPS`                         | Toggle Caps Lock on/off         |
| Pinch on `SPACE`                        | Insert a space                  |
| Pinch on `ENTER`                        | Start a new line                |
| Pinch on `BACK`                         | Delete the last character       |
| `q` (keyboard)                          | Quit the application             |
| `Esc` (keyboard)                        | Quit the application             |
| Close the window                        | Quit the application (clean exit)|

---

## Configuration

All tunable values live in `config.py`:

| Variable             | Purpose                                             |
|-----------------------|------------------------------------------------------|
| `CAMERA_INDEX`         | Which webcam to use (0 = default)                   |
| `FRAME_WIDTH/HEIGHT`   | Capture resolution                                  |
| `PINCH_THRESHOLD`      | Max pixel distance counted as a pinch               |
| `CURSOR_SMOOTHING`     | EMA smoothing factor (higher = smoother, more lag)  |
| `CLICK_COOLDOWN`       | Minimum seconds between accepted clicks             |
| `SHOW_LANDMARKS`       | Toggle the hand skeleton overlay                    |
| `KEY_WIDTH/KEY_HEIGHT` | Base pixel size of keyboard keys                    |

Adjust these to tune sensitivity and layout for your webcam and lighting
conditions.

---

## Project Architecture

```
                ┌────────────────┐
                │   camera.py     │  Captures BGR frames from webcam
                └───────┬─────────┘
                        │ frame
                        ▼
                ┌────────────────┐
                │ hand_tracker.py │  MediaPipe Tasks HandLandmarker
                └───────┬─────────┘  (VIDEO running mode)
                        │ landmarks
                        ▼
              ┌──────────────────────┐
              │ gesture_detector.py   │  Smoothing + pinch/click detection
              └───────┬───────────────┘
                      │ cursor pos, click events
                      ▼
      ┌───────────────────────────────┐
      │ keyboard_layout.py             │  Hit-testing against key rects
      └───────┬─────────────────────────┘
              │ hovered/clicked key
              ▼
      ┌───────────────────────────────┐
      │ keyboard_ui.py                 │  Dark-theme OpenCV rendering
      └───────┬─────────────────────────┘
              │
              ▼
      ┌───────────────────────────────┐
      │ virtual_keyboard.py             │  Orchestrates everything,
      │ (main loop + TypingState)       │  owns the typed-text buffer
      └───────────────────────────────┘
```

Each module has a single responsibility, has no circular dependencies,
and is independently testable (e.g. `gesture_detector.py` and
`keyboard_layout.py` have zero dependency on MediaPipe or OpenCV camera
I/O).

---

## Troubleshooting

**"Could not open webcam at index 0"**
- Make sure no other application (Zoom, Teams, another Python script) is
  using the camera.
- Try changing `CAMERA_INDEX` in `config.py` to `1` or `2` if you have
  multiple cameras.

**Hand not detected / tracking is unstable**
- Ensure good, even lighting — avoid strong backlight.
- Keep your hand fully within the frame.
- Lower `MIN_DETECTION_CONFIDENCE` / `MIN_TRACKING_CONFIDENCE` slightly
  in `config.py` if detection is too strict.

**Clicks register too easily / too rarely**
- Decrease `PINCH_THRESHOLD` if clicks trigger accidentally.
- Increase `PINCH_THRESHOLD` if pinches aren't being recognized.
- Adjust `CLICK_COOLDOWN` to control how fast repeated clicks are allowed.

**Cursor feels laggy or jittery**
- Lower `CURSOR_SMOOTHING` (e.g. `0.4`) for more responsiveness.
- Raise it (e.g. `0.75`) for smoother but slower motion.

**No click sound plays**
- Confirm `assets/click.wav` exists.
- `playsound` on some Windows setups requires the `pyobjc`/`pygobject`
  equivalents on macOS/Linux — on Windows it should work out of the box
  with `pip install playsound==1.3.0`. If it doesn't, check that no
  antivirus is blocking process spawning.

**Model download fails**
- Check your internet connection and try again — `download_model.py` can
  be re-run safely at any time.
- If your network blocks the URL, manually download the file from:
  `https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task`
  and place it at `models/hand_landmarker.task`.

**Application won't close / window frozen**
- Click on the video window first to give it keyboard focus, then press
  `q` or `Esc`.
- As a last resort, press `Ctrl+C` in the terminal.

---

## Notes on the MediaPipe Tasks API

This project uses `mediapipe.tasks.python.vision.HandLandmarker` in
**VIDEO** running mode, which requires strictly increasing millisecond
timestamps per frame — handled internally by `HandTracker` in
`hand_tracker.py`. The legacy `mp.solutions.hands` API is never imported
or used anywhere in this codebase.
