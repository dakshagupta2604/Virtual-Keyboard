"""OpenCV-based rendering of the virtual keyboard, cursor, hand skeleton,
typed-text panel, and heads-up display — all styled with a dark theme.
"""
from typing import List, Optional, Tuple

import cv2
import numpy as np

from keyboard_layout import Key

# --- Dark theme color palette (BGR order, since OpenCV uses BGR) ---
COLOR_KEY = (58, 50, 46)
COLOR_KEY_SPECIAL = (72, 54, 44)
COLOR_KEY_HOVER = (150, 110, 40)
COLOR_KEY_CLICK = (60, 200, 90)
COLOR_KEY_BORDER = (90, 82, 78)
COLOR_TEXT = (235, 235, 235)
COLOR_TEXT_DIM = (150, 150, 150)
COLOR_ACCENT = (60, 200, 255)
COLOR_CURSOR = (60, 200, 255)
COLOR_CURSOR_PINCH = (60, 255, 120)
COLOR_LANDMARK = (255, 180, 60)
COLOR_CONNECTION = (100, 100, 220)
COLOR_PANEL = (20, 18, 16)


def draw_dark_panel(frame: np.ndarray, x: int, y: int, w: int, h: int,
                     alpha: float = 0.85) -> None:
    """Draws a semi-transparent dark panel as a background layer.

    Args:
        frame: The BGR frame to draw onto (modified in place).
        x: Panel top-left X coordinate.
        y: Panel top-left Y coordinate.
        w: Panel width in pixels.
        h: Panel height in pixels.
        alpha: Opacity of the panel (0 = invisible, 1 = fully opaque).
    """
    overlay = frame.copy()
    cv2.rectangle(overlay, (x, y), (x + w, y + h), COLOR_PANEL, -1)
    cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)


def _display_label(label: str, caps_active: bool, shift_active: bool) -> str:
    """Computes the glyph shown on a key given the current Shift/Caps state.

    Args:
        label: The raw key label (always stored upper-case internally).
        caps_active: Whether Caps Lock is toggled on.
        shift_active: Whether Shift is toggled on.

    Returns:
        The single-character glyph to render, or the original label for
        multi-character (special) keys.
    """
    if len(label) == 1 and label.isalpha():
        upper = caps_active != shift_active  # XOR: exactly one active -> upper
        return label.upper() if upper else label.lower()
    return label


def draw_keyboard(
    frame: np.ndarray,
    keys: List[Key],
    hovered_label: Optional[str],
    clicked_label: Optional[str],
    caps_active: bool,
    shift_active: bool,
) -> None:
    """Draws every key of the keyboard with hover/click/toggle highlighting.

    Args:
        frame: The BGR frame to draw onto (modified in place).
        keys: The positioned Key rectangles to render.
        hovered_label: Label of the key currently under the cursor, if any.
        clicked_label: Label of the most recently clicked key, if any
            (used to flash a "pressed" highlight for a few frames).
        caps_active: Whether Caps Lock is currently toggled on.
        shift_active: Whether Shift is currently toggled on.
    """
    for key in keys:
        if key.label == clicked_label:
            color = COLOR_KEY_CLICK
        elif key.label == hovered_label:
            color = COLOR_KEY_HOVER
        elif key.label == "CAPS" and caps_active:
            color = COLOR_KEY_HOVER
        elif key.label == "SHIFT" and shift_active:
            color = COLOR_KEY_HOVER
        elif key.is_special:
            color = COLOR_KEY_SPECIAL
        else:
            color = COLOR_KEY

        top_left = (key.x, key.y)
        bottom_right = (key.x + key.w, key.y + key.h)
        cv2.rectangle(frame, top_left, bottom_right, color, -1, cv2.LINE_AA)
        cv2.rectangle(frame, top_left, bottom_right, COLOR_KEY_BORDER, 1, cv2.LINE_AA)

        display_label = _display_label(key.label, caps_active, shift_active)
        font_scale = 0.75 if len(display_label) == 1 else 0.5
        (text_w, text_h), _ = cv2.getTextSize(
            display_label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, 2
        )
        text_x = key.x + (key.w - text_w) // 2
        text_y = key.y + (key.h + text_h) // 2
        cv2.putText(
            frame, display_label, (text_x, text_y), cv2.FONT_HERSHEY_SIMPLEX,
            font_scale, COLOR_TEXT, 2, cv2.LINE_AA,
        )


def draw_text_output(
    frame: np.ndarray, x: int, y: int, w: int, h: int, text_lines: List[str]
) -> None:
    """Draws the typed-text output panel above the keyboard.

    Args:
        frame: The BGR frame to draw onto (modified in place).
        x: Panel top-left X coordinate.
        y: Panel top-left Y coordinate.
        w: Panel width in pixels.
        h: Panel height in pixels.
        text_lines: Pre-wrapped lines of typed text to display; only the
            most recent lines that fit in `h` are shown.
    """
    draw_dark_panel(frame, x, y, w, h, alpha=0.9)
    cv2.rectangle(frame, (x, y), (x + w, y + h), COLOR_KEY_BORDER, 1, cv2.LINE_AA)

    line_height = 28
    max_visible = max(1, h // line_height)
    visible_lines = text_lines[-max_visible:] if text_lines else [""]

    for i, line in enumerate(visible_lines):
        ty = y + 28 + i * line_height
        cv2.putText(
            frame, line, (x + 12, ty), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
            COLOR_TEXT, 2, cv2.LINE_AA,
        )

    # Blinking-style caret after the last character of the last line.
    (last_w, _), _ = cv2.getTextSize(
        visible_lines[-1], cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2
    )
    caret_x = min(x + 12 + last_w + 6, x + w - 14)
    caret_y = y + 28 + (len(visible_lines) - 1) * line_height
    cv2.putText(
        frame, "|", (caret_x, caret_y), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
        COLOR_ACCENT, 2, cv2.LINE_AA,
    )


def draw_cursor(frame: np.ndarray, position: Tuple[int, int], is_pinching: bool) -> None:
    """Draws the fingertip cursor marker.

    Args:
        frame: The BGR frame to draw onto (modified in place).
        position: (x, y) pixel position of the cursor.
        is_pinching: Whether a pinch gesture is currently active — changes
            the cursor's color and size to give immediate visual feedback.
    """
    color = COLOR_CURSOR_PINCH if is_pinching else COLOR_CURSOR
    radius = 14 if is_pinching else 10
    cv2.circle(frame, position, radius, color, -1, cv2.LINE_AA)
    cv2.circle(frame, position, radius + 4, color, 2, cv2.LINE_AA)


def draw_hand_skeleton(
    frame: np.ndarray,
    points_px: List[Tuple[int, int]],
    connections: List[Tuple[int, int]],
) -> None:
    """Draws the hand landmark skeleton (joints + connecting bones).

    Args:
        frame: The BGR frame to draw onto (modified in place).
        points_px: List of 21 (x, y) pixel positions, one per landmark.
        connections: List of (start_idx, end_idx) index pairs to connect
            with a line, forming the hand skeleton.
    """
    for start_idx, end_idx in connections:
        if start_idx < len(points_px) and end_idx < len(points_px):
            cv2.line(
                frame, points_px[start_idx], points_px[end_idx],
                COLOR_CONNECTION, 2, cv2.LINE_AA,
            )
    for point in points_px:
        cv2.circle(frame, point, 4, COLOR_LANDMARK, -1, cv2.LINE_AA)


def draw_hud(
    frame: np.ndarray,
    fps: float,
    cursor_pos: Optional[Tuple[int, int]],
    caps_active: bool,
    shift_active: bool,
) -> None:
    """Draws the heads-up display: FPS, cursor position, and toggle states.

    Args:
        frame: The BGR frame to draw onto (modified in place).
        fps: Current smoothed frames-per-second estimate.
        cursor_pos: Current smoothed cursor position, or None if no hand
            is currently detected.
        caps_active: Whether Caps Lock is toggled on.
        shift_active: Whether Shift is toggled on.
    """
    cv2.putText(
        frame, f"FPS: {fps:.1f}", (12, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
        COLOR_ACCENT, 2, cv2.LINE_AA,
    )

    pos_text = f"Cursor: {cursor_pos}" if cursor_pos else "Cursor: (no hand)"
    cv2.putText(
        frame, pos_text, (12, 48), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
        COLOR_TEXT_DIM, 2, cv2.LINE_AA,
    )

    state_text = (
        f"CAPS: {'ON' if caps_active else 'off'}  "
        f"SHIFT: {'ON' if shift_active else 'off'}"
    )
    cv2.putText(
        frame, state_text, (12, 72), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
        COLOR_TEXT_DIM, 2, cv2.LINE_AA,
    )

    quit_text = "Press 'q' or 'Esc' to quit"
    (text_w, _), _ = cv2.getTextSize(quit_text, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)
    cv2.putText(
        frame, quit_text, (frame.shape[1] - text_w - 12, 24),
        cv2.FONT_HERSHEY_SIMPLEX, 0.55, COLOR_TEXT_DIM, 1, cv2.LINE_AA,
    )
