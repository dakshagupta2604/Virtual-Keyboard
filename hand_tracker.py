"""Hand landmark detection built on the MediaPipe **Tasks** API.

IMPORTANT: This module deliberately uses the modern
`mediapipe.tasks.python.vision.HandLandmarker` API and never the legacy
`mp.solutions.hands` API, per project requirements.
"""
import os
import time
from dataclasses import dataclass
from typing import List, Tuple

import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision


@dataclass
class HandLandmark:
    """A single hand landmark in normalized [0, 1] image coordinates."""
    x: float
    y: float
    z: float


@dataclass
class HandResult:
    """Result of a hand-detection pass for a single detected hand."""
    landmarks: List[HandLandmark]
    handedness: str


# Connections between landmark indices, used for drawing the hand skeleton.
# Matches the standard 21-point MediaPipe hand topology.
HAND_CONNECTIONS: List[Tuple[int, int]] = [
    (0, 1), (1, 2), (2, 3), (3, 4),          # Thumb
    (0, 5), (5, 6), (6, 7), (7, 8),          # Index finger
    (5, 9), (9, 10), (10, 11), (11, 12),     # Middle finger
    (9, 13), (13, 14), (14, 15), (15, 16),   # Ring finger
    (13, 17), (17, 18), (18, 19), (19, 20),  # Pinky finger
    (0, 17),                                 # Palm base
]

# Landmark indices of interest for gesture control.
INDEX_FINGER_TIP = 8
THUMB_TIP = 4


class HandTracker:
    """Wraps `mediapipe.tasks.python.vision.HandLandmarker` for live video.

    Uses the VIDEO running mode, which requires strictly increasing
    timestamps for each processed frame — this class manages that
    internally so callers only need to pass frames.
    """

    def __init__(
        self,
        model_path: str,
        num_hands: int = 1,
        min_detection_confidence: float = 0.5,
        min_presence_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
    ) -> None:
        """Initializes the underlying HandLandmarker task.

        Args:
            model_path: Path to the `hand_landmarker.task` model file.
            num_hands: Maximum number of hands to detect simultaneously.
            min_detection_confidence: Minimum confidence for initial hand
                detection to be considered successful.
            min_presence_confidence: Minimum confidence for hand presence
                to be considered valid during tracking.
            min_tracking_confidence: Minimum confidence for landmark
                tracking between frames.

        Raises:
            FileNotFoundError: If the model file does not exist on disk.
        """
        if not os.path.isfile(model_path):
            raise FileNotFoundError(
                f"Hand landmarker model not found at '{model_path}'. "
                "Run download_model.py first (or launch virtual_keyboard.py, "
                "which downloads it automatically)."
            )

        base_options = mp_python.BaseOptions(model_asset_path=model_path)
        options = mp_vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=mp_vision.RunningMode.VIDEO,
            num_hands=num_hands,
            min_hand_detection_confidence=min_detection_confidence,
            min_hand_presence_confidence=min_presence_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )
        self._landmarker = mp_vision.HandLandmarker.create_from_options(options)
        self._start_time = time.monotonic()
        self._last_timestamp_ms = -1

    def _next_timestamp_ms(self) -> int:
        """Generates a strictly increasing timestamp for VIDEO mode.

        Returns:
            A millisecond timestamp guaranteed to be greater than the
            previous one returned by this method.
        """
        ts = int((time.monotonic() - self._start_time) * 1000)
        if ts <= self._last_timestamp_ms:
            ts = self._last_timestamp_ms + 1
        self._last_timestamp_ms = ts
        return ts

    def detect(self, frame_rgb: np.ndarray) -> List[HandResult]:
        """Runs hand landmark detection on a single RGB frame.

        Args:
            frame_rgb: An HxWx3 RGB image (numpy array, dtype=uint8).

        Returns:
            A list of HandResult objects, one per detected hand (typically
            0 or 1 hand when `num_hands=1`).
        """
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)
        timestamp_ms = self._next_timestamp_ms()
        result = self._landmarker.detect_for_video(mp_image, timestamp_ms)

        hands: List[HandResult] = []
        if result.hand_landmarks:
            for i, hand_lms in enumerate(result.hand_landmarks):
                landmarks = [HandLandmark(x=lm.x, y=lm.y, z=lm.z) for lm in hand_lms]
                handedness = "Unknown"
                if result.handedness and len(result.handedness) > i:
                    handedness = result.handedness[i][0].category_name
                hands.append(HandResult(landmarks=landmarks, handedness=handedness))
        return hands

    def close(self) -> None:
        """Releases the underlying MediaPipe task resources."""
        self._landmarker.close()

    def __enter__(self) -> "HandTracker":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
