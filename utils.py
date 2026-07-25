"""Miscellaneous helper utilities: distance math, FPS counting, and
non-blocking audio feedback.
"""
import math
import os
import threading
import time
from collections import deque
from typing import Deque, Tuple


def euclidean_distance(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    """Returns the Euclidean distance between two 2D points.

    Args:
        a: First point as (x, y).
        b: Second point as (x, y).

    Returns:
        The straight-line distance between `a` and `b`.
    """
    return math.hypot(a[0] - b[0], a[1] - b[1])


class FPSCounter:
    """Tracks a rolling-average FPS using a sliding window of timestamps."""

    def __init__(self, window_size: int = 30) -> None:
        """Initializes the counter.

        Args:
            window_size: Number of most-recent frames to average over.
        """
        self._timestamps: Deque[float] = deque(maxlen=window_size)

    def tick(self) -> float:
        """Registers a new frame and returns the current smoothed FPS.

        Returns:
            The estimated frames-per-second based on the recent window,
            or 0.0 if not enough samples have been collected yet.
        """
        now = time.monotonic()
        self._timestamps.append(now)
        if len(self._timestamps) < 2:
            return 0.0
        elapsed = self._timestamps[-1] - self._timestamps[0]
        if elapsed <= 0:
            return 0.0
        return (len(self._timestamps) - 1) / elapsed


class ClickSoundPlayer:
    """Plays a click sound effect asynchronously so it never blocks the UI
    thread (important for keeping the video loop at a smooth frame rate).
    """

    def __init__(self, sound_path: str) -> None:
        """Initializes the sound player.

        Args:
            sound_path: Path to a .wav file. If the file is missing,
                playback is silently disabled after printing a warning.
        """
        self._sound_path = sound_path
        self._enabled = os.path.isfile(sound_path)
        if not self._enabled:
            print(
                f"[WARN] Click sound not found at '{sound_path}'. "
                "Audio feedback disabled."
            )

    def play(self) -> None:
        """Plays the click sound in a background thread (non-blocking)."""
        if not self._enabled:
            return
        threading.Thread(target=self._play_sync, daemon=True).start()

    def _play_sync(self) -> None:
        """Synchronously plays the sound file; runs on a worker thread."""
        try:
            from playsound import playsound
            playsound(self._sound_path)
        except Exception as exc:  # pragma: no cover - best-effort audio only
            print(f"[WARN] Failed to play click sound: {exc}")
