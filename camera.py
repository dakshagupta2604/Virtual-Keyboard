"""Webcam capture wrapper built on OpenCV's VideoCapture.

Isolates all camera-specific setup (backend selection, resolution) from
the rest of the application, and provides a context-manager interface
for guaranteed cleanup.
"""
from typing import Optional, Tuple

import cv2
import numpy as np

import config


class Camera:
    """Thin wrapper around cv2.VideoCapture with sensible Windows defaults."""

    def __init__(
        self,
        index: int = config.CAMERA_INDEX,
        width: int = config.FRAME_WIDTH,
        height: int = config.FRAME_HEIGHT,
    ) -> None:
        """Opens the webcam.

        Args:
            index: OS camera index (0 = default webcam).
            width: Desired capture width in pixels.
            height: Desired capture height in pixels.

        Raises:
            RuntimeError: If the camera cannot be opened by any backend.
        """
        # CAP_DSHOW is generally the fastest and most reliable backend on
        # Windows; fall back to the platform default if unavailable.
        self._cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        if not self._cap.isOpened():
            self._cap.release()
            self._cap = cv2.VideoCapture(index)
        if not self._cap.isOpened():
            raise RuntimeError(
                f"Could not open webcam at index {index}. Check that it is "
                "connected, drivers are installed, and it is not already "
                "in use by another application."
            )
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        """Reads a single frame from the camera.

        Returns:
            A tuple (success, frame). `frame` is a BGR numpy array on
            success, or None if the read failed.
        """
        success, frame = self._cap.read()
        if not success:
            return False, None
        return True, frame

    def release(self) -> None:
        """Releases the underlying camera device."""
        self._cap.release()

    def __enter__(self) -> "Camera":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.release()
