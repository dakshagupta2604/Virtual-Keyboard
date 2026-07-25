"""Gesture detection: pinch-to-click recognition, cursor smoothing, and
click debouncing.

These utilities operate purely on pixel coordinates and time, so they
have no dependency on MediaPipe and can be unit tested in isolation.
"""
import time
from typing import Optional, Tuple

import config


class CursorSmoother:
    """Exponentially smooths a 2D point to reduce fingertip jitter.

    Without smoothing, small frame-to-frame tracking noise makes the
    on-screen cursor visibly shake. This applies a simple exponential
    moving average (EMA) filter.
    """

    def __init__(self, smoothing: float = config.CURSOR_SMOOTHING) -> None:
        """Initializes the smoother.

        Args:
            smoothing: Value in (0, 1). Higher values produce smoother
                but laggier motion; lower values are more responsive but
                jitterier.
        """
        self._smoothing = smoothing
        self._current: Optional[Tuple[float, float]] = None

    def update(self, point: Tuple[int, int]) -> Tuple[int, int]:
        """Feeds in a new raw point and returns the smoothed position.

        Args:
            point: The raw (x, y) pixel coordinates observed this frame.

        Returns:
            The smoothed (x, y) integer pixel coordinates.
        """
        if self._current is None:
            self._current = (float(point[0]), float(point[1]))
        else:
            prev_x, prev_y = self._current
            raw_x, raw_y = point
            new_x = prev_x + (raw_x - prev_x) * (1.0 - self._smoothing)
            new_y = prev_y + (raw_y - prev_y) * (1.0 - self._smoothing)
            self._current = (new_x, new_y)
        return int(self._current[0]), int(self._current[1])

    def reset(self) -> None:
        """Clears smoothing history (call when the hand is lost/re-found)."""
        self._current = None


class PinchClickDetector:
    """Detects a thumb-index pinch gesture and debounces repeated clicks."""

    def __init__(
        self,
        pinch_threshold: float = config.PINCH_THRESHOLD,
        click_cooldown: float = config.CLICK_COOLDOWN,
    ) -> None:
        """Initializes the pinch/click detector.

        Args:
            pinch_threshold: Maximum pixel distance between the thumb tip
                and index fingertip for the gesture to count as a pinch.
            click_cooldown: Minimum seconds between two accepted clicks,
                preventing accidental repeated presses from a held pinch.
        """
        self._pinch_threshold = pinch_threshold
        self._click_cooldown = click_cooldown
        self._was_pinching = False
        self._last_click_time = 0.0

    def update(self, thumb_px: Tuple[int, int], index_px: Tuple[int, int]) -> bool:
        """Updates pinch state for the current frame and reports clicks.

        A "click" fires only on the rising edge of a pinch (the instant
        the fingers come together), not on every frame the pinch is held,
        and is further gated by a cooldown timer to avoid double-firing.

        Args:
            thumb_px: Pixel coordinates of the thumb tip.
            index_px: Pixel coordinates of the index fingertip.

        Returns:
            True if a new click should be registered this frame.
        """
        dist = ((thumb_px[0] - index_px[0]) ** 2 + (thumb_px[1] - index_px[1]) ** 2) ** 0.5
        is_pinching_now = dist < self._pinch_threshold

        clicked = False
        now = time.monotonic()
        if is_pinching_now and not self._was_pinching:
            if now - self._last_click_time >= self._click_cooldown:
                clicked = True
                self._last_click_time = now

        self._was_pinching = is_pinching_now
        return clicked

    @property
    def is_pinching(self) -> bool:
        """Whether the most recently processed frame was mid-pinch."""
        return self._was_pinching
