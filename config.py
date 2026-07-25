"""Central configuration for tunable Virtual Keyboard parameters.

Every value that a user might reasonably want to tweak (camera settings,
gesture sensitivity, layout geometry, file paths) lives here so the rest
of the codebase never hard-codes "magic numbers".
"""

# --- Camera settings ---
CAMERA_INDEX: int = 0
FRAME_WIDTH: int = 1280
FRAME_HEIGHT: int = 720

# --- Gesture settings ---
# Maximum pixel distance between thumb tip and index fingertip for the
# gesture to be recognized as a pinch ("click").
PINCH_THRESHOLD: float = 40.0
# Cursor smoothing factor in the range (0, 1). Higher = smoother motion
# but more input lag; lower = more responsive but jitterier.
CURSOR_SMOOTHING: float = 0.6
# Minimum time (in seconds) between two accepted key clicks. Prevents a
# single held pinch, or rapid re-pinching, from registering many presses.
CLICK_COOLDOWN: float = 0.4

# --- Hand tracking settings ---
SHOW_LANDMARKS: bool = True
MAX_NUM_HANDS: int = 1
MIN_DETECTION_CONFIDENCE: float = 0.6
MIN_PRESENCE_CONFIDENCE: float = 0.6
MIN_TRACKING_CONFIDENCE: float = 0.5

# --- Keyboard layout geometry (pixels) ---
KEY_WIDTH: int = 70
KEY_HEIGHT: int = 60
KEY_PADDING: int = 8
KEYBOARD_ORIGIN_X: int = 40
KEYBOARD_ORIGIN_Y: int = 300

# --- Text output panel geometry (pixels) ---
TEXT_PANEL_X: int = 40
TEXT_PANEL_Y: int = 100
TEXT_PANEL_WIDTH: int = 900
TEXT_PANEL_HEIGHT: int = 150
TEXT_PANEL_MAX_CHARS_PER_LINE: int = 60

# --- File paths ---
MODEL_PATH: str = "models/hand_landmarker.task"
CLICK_SOUND_PATH: str = "assets/click.wav"

# --- Model download source ---
MODEL_URL: str = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)
