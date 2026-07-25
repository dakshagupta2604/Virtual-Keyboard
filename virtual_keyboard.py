"""Virtual Keyboard: type using hand gestures tracked from a webcam.

This is the application entry point. It wires together the camera, the
MediaPipe Tasks hand tracker, gesture detection, the keyboard layout, and
the OpenCV UI renderer into a single real-time loop.

Controls:
    - Move your index fingertip over a key to hover/highlight it.
    - Pinch (touch your index fingertip and thumb tip together) to
      "click" the currently hovered key.
    - Press 'q' or 'Esc' (or close the window) to quit.

Run with:
    python virtual_keyboard.py
"""
import os
import sys
from typing import List, Optional, Tuple

import cv2

import config
import keyboard_ui as ui
from camera import Camera
from download_model import download_model
from gesture_detector import CursorSmoother, PinchClickDetector
from hand_tracker import HAND_CONNECTIONS, INDEX_FINGER_TIP, THUMB_TIP, HandTracker
from keyboard_layout import Key, build_layout, compute_key_rects
from utils import ClickSoundPlayer, FPSCounter

WINDOW_NAME = "Virtual Keyboard"
# Number of frames to keep the "click flash" highlight visible for.
CLICK_FLASH_FRAMES = 6


class TypingState:
    """Holds the current typed-text buffer and Shift/Caps toggle state."""

    def __init__(self) -> None:
        """Initializes an empty typing buffer with no active modifiers."""
        self.lines: List[str] = [""]
        self.caps_active: bool = False
        self.shift_active: bool = False

    def _current_line(self) -> str:
        """Returns the line currently being edited (the last line)."""
        return self.lines[-1]

    def _set_current_line(self, text: str) -> None:
        """Replaces the content of the line currently being edited."""
        self.lines[-1] = text

    def apply_key(self, label: str) -> None:
        """Applies the effect of a single key press to the typing buffer.

        Args:
            label: The raw key label, e.g. "A", "1", "SPACE", "ENTER",
                "BACK", "SHIFT", or "CAPS".
        """
        if label == "SPACE":
            self._set_current_line(self._current_line() + " ")
        elif label == "ENTER":
            self.lines.append("")
        elif label == "BACK":
            current = self._current_line()
            if current:
                self._set_current_line(current[:-1])
            elif len(self.lines) > 1:
                self.lines.pop()
        elif label == "SHIFT":
            self.shift_active = not self.shift_active
        elif label == "CAPS":
            self.caps_active = not self.caps_active
        else:
            # Regular alphanumeric character key.
            char = label
            if char.isalpha():
                upper = self.caps_active != self.shift_active  # XOR
                char = char.upper() if upper else char.lower()
                if self.shift_active:
                    self.shift_active = False  # Shift is a one-shot modifier
            self._set_current_line(self._current_line() + char)

    def wrapped_lines(self, max_chars: int) -> List[str]:
        """Returns the buffer's lines word-wrapped to a max character width.

        Args:
            max_chars: Maximum characters per displayed line.

        Returns:
            A flat list of display-ready lines, with long lines split
            across multiple entries.
        """
        wrapped: List[str] = []
        for line in self.lines:
            if not line:
                wrapped.append("")
                continue
            for i in range(0, len(line), max_chars):
                wrapped.append(line[i:i + max_chars])
        return wrapped


def _landmarks_to_pixels(landmarks, frame_w: int, frame_h: int) -> List[Tuple[int, int]]:
    """Converts normalized [0, 1] landmarks into pixel coordinates.

    Args:
        landmarks: List of HandLandmark objects with normalized x, y.
        frame_w: Frame width in pixels.
        frame_h: Frame height in pixels.

    Returns:
        A list of (x, y) integer pixel coordinates, one per landmark.
    """
    return [(int(lm.x * frame_w), int(lm.y * frame_h)) for lm in landmarks]


def _find_hovered_key(keys: List[Key], point: Tuple[int, int]) -> Optional[Key]:
    """Finds the key whose rectangle contains `point`, if any.

    Args:
        keys: All positioned keys on the keyboard.
        point: The (x, y) pixel position to test (typically the cursor).

    Returns:
        The Key under the point, or None if the point is outside every key.
    """
    for key in keys:
        if key.contains(*point):
            return key
    return None


def main() -> None:
    """Runs the Virtual Keyboard application's main loop."""
    # Ensure the hand landmark model is present before doing anything else.
    try:
        download_model()
    except Exception:
        print("[FATAL] Could not obtain the hand landmarker model. Exiting.")
        sys.exit(1)

    if not os.path.isfile(config.MODEL_PATH):
        print(f"[FATAL] Model file missing at '{config.MODEL_PATH}'. Exiting.")
        sys.exit(1)

    layout = build_layout()
    keys = compute_key_rects(
        layout,
        origin_x=config.KEYBOARD_ORIGIN_X,
        origin_y=config.KEYBOARD_ORIGIN_Y,
        key_width=config.KEY_WIDTH,
        key_height=config.KEY_HEIGHT,
        padding=config.KEY_PADDING,
    )

    smoother = CursorSmoother()
    pinch_detector = PinchClickDetector()
    fps_counter = FPSCounter()
    sound_player = ClickSoundPlayer(config.CLICK_SOUND_PATH)
    typing_state = TypingState()

    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)

    clicked_label: Optional[str] = None
    clicked_frames_remaining = 0

    try:
        with Camera() as camera, HandTracker(
            model_path=config.MODEL_PATH,
            num_hands=config.MAX_NUM_HANDS,
            min_detection_confidence=config.MIN_DETECTION_CONFIDENCE,
            min_presence_confidence=config.MIN_PRESENCE_CONFIDENCE,
            min_tracking_confidence=config.MIN_TRACKING_CONFIDENCE,
        ) as tracker:
            while True:
                success, frame_bgr = camera.read()
                if not success or frame_bgr is None:
                    print("[WARN] Failed to read frame from camera. Stopping.")
                    break

                frame_bgr = cv2.flip(frame_bgr, 1)  # Mirror for intuitive control
                frame_h, frame_w = frame_bgr.shape[:2]
                frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)

                hands = tracker.detect(frame_rgb)

                hovered_label: Optional[str] = None
                cursor_px: Optional[Tuple[int, int]] = None
                is_pinching = False

                if hands:
                    hand = hands[0]
                    points_px = _landmarks_to_pixels(hand.landmarks, frame_w, frame_h)

                    if config.SHOW_LANDMARKS:
                        ui.draw_hand_skeleton(frame_bgr, points_px, HAND_CONNECTIONS)

                    index_raw = points_px[INDEX_FINGER_TIP]
                    thumb_raw = points_px[THUMB_TIP]

                    cursor_px = smoother.update(index_raw)

                    hovered_key = _find_hovered_key(keys, cursor_px)
                    hovered_label = hovered_key.label if hovered_key else None

                    just_clicked = pinch_detector.update(thumb_raw, index_raw)
                    is_pinching = pinch_detector.is_pinching

                    if just_clicked and hovered_key is not None:
                        typing_state.apply_key(hovered_key.label)
                        sound_player.play()
                        clicked_label = hovered_key.label
                        clicked_frames_remaining = CLICK_FLASH_FRAMES
                else:
                    smoother.reset()

                if clicked_frames_remaining > 0:
                    clicked_frames_remaining -= 1
                else:
                    clicked_label = None

                # --- Rendering (dark theme UI) ---
                ui.draw_text_output(
                    frame_bgr,
                    config.TEXT_PANEL_X, config.TEXT_PANEL_Y,
                    config.TEXT_PANEL_WIDTH, config.TEXT_PANEL_HEIGHT,
                    typing_state.wrapped_lines(config.TEXT_PANEL_MAX_CHARS_PER_LINE),
                )
                ui.draw_keyboard(
                    frame_bgr, keys, hovered_label, clicked_label,
                    typing_state.caps_active, typing_state.shift_active,
                )
                if cursor_px is not None:
                    ui.draw_cursor(frame_bgr, cursor_px, is_pinching)

                fps = fps_counter.tick()
                ui.draw_hud(
                    frame_bgr, fps, cursor_px,
                    typing_state.caps_active, typing_state.shift_active,
                )

                cv2.imshow(WINDOW_NAME, frame_bgr)

                key = cv2.waitKey(1) & 0xFF
                if key == ord('q') or key == 27:  # 'q' or Esc
                    break
                # Also exit cleanly if the user closes the window via the 'X'.
                if cv2.getWindowProperty(WINDOW_NAME, cv2.WND_PROP_VISIBLE) < 1:
                    break

    except (RuntimeError, FileNotFoundError) as exc:
        print(f"[FATAL] {exc}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n[INFO] Interrupted by user.")
    finally:
        cv2.destroyAllWindows()
        print("[INFO] Application exited cleanly.")


if __name__ == "__main__":
    main()
