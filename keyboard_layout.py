"""Keyboard layout definitions for the Virtual Keyboard application.

This module defines the logical QWERTY layout (number row, letter rows,
and special keys: Space, Enter, Backspace, Shift, Caps Lock) and provides
utilities to convert that logical layout into pixel-positioned rectangles
that can be rendered and hit-tested against a fingertip cursor.
"""
from dataclasses import dataclass
from typing import Dict, List, Tuple

# --- Special key label constants (also used as display labels) ---
KEY_SPACE = "SPACE"
KEY_ENTER = "ENTER"
KEY_BACKSPACE = "BACK"
KEY_SHIFT = "SHIFT"
KEY_CAPS = "CAPS"


@dataclass
class KeyDef:
    """Logical definition of a single keyboard key, before positioning.

    Attributes:
        label: The text/glyph identifying the key (e.g. "A", "SPACE").
        row: Zero-indexed row number (0 = top/number row).
        col: Zero-indexed column position within its row.
        width_units: Width expressed in "standard key units" — a normal
            alphanumeric key is 1.0; wider keys (Space, Enter, ...) use
            a larger value.
        is_special: True for functional (non-character) keys.
    """
    label: str
    row: int
    col: int
    width_units: float = 1.0
    is_special: bool = False


def build_layout() -> List[KeyDef]:
    """Builds the full logical keyboard layout.

    Layout:
        Row 0: 1 2 3 4 5 6 7 8 9 0
        Row 1: Q W E R T Y U I O P
        Row 2: A S D F G H J K L
        Row 3: SHIFT Z X C V B N M BACK
        Row 4: CAPS SPACE ENTER

    Returns:
        A flat list of KeyDef objects describing every key. Positions are
        logical (row/col), not yet converted to pixels.
    """
    layout: List[KeyDef] = []

    # Row 0: number row
    for col, ch in enumerate("1234567890"):
        layout.append(KeyDef(label=ch, row=0, col=col))

    # Row 1: QWERTYUIOP
    for col, ch in enumerate("QWERTYUIOP"):
        layout.append(KeyDef(label=ch, row=1, col=col))

    # Row 2: ASDFGHJKL
    for col, ch in enumerate("ASDFGHJKL"):
        layout.append(KeyDef(label=ch, row=2, col=col))

    # Row 3: SHIFT + ZXCVBNM + BACKSPACE
    layout.append(KeyDef(label=KEY_SHIFT, row=3, col=0, width_units=1.5, is_special=True))
    row3_letters = "ZXCVBNM"
    for i, ch in enumerate(row3_letters):
        layout.append(KeyDef(label=ch, row=3, col=i + 1))
    layout.append(
        KeyDef(label=KEY_BACKSPACE, row=3, col=len(row3_letters) + 1,
               width_units=1.5, is_special=True)
    )

    # Row 4: CAPS + SPACE + ENTER
    layout.append(KeyDef(label=KEY_CAPS, row=4, col=0, width_units=1.5, is_special=True))
    layout.append(KeyDef(label=KEY_SPACE, row=4, col=1, width_units=5.0, is_special=True))
    layout.append(KeyDef(label=KEY_ENTER, row=4, col=2, width_units=2.5, is_special=True))

    return layout


@dataclass
class Key:
    """A keyboard key positioned on-screen as a pixel rectangle."""
    label: str
    x: int
    y: int
    w: int
    h: int
    is_special: bool = False

    def contains(self, px: int, py: int) -> bool:
        """Checks whether the point (px, py) lies inside this key's rect.

        Args:
            px: X pixel coordinate to test.
            py: Y pixel coordinate to test.

        Returns:
            True if the point falls within this key's bounding box.
        """
        return self.x <= px <= self.x + self.w and self.y <= py <= self.y + self.h

    @property
    def center(self) -> Tuple[int, int]:
        """The (x, y) pixel center of the key."""
        return self.x + self.w // 2, self.y + self.h // 2


def compute_key_rects(
    layout: List[KeyDef],
    origin_x: int,
    origin_y: int,
    key_width: int,
    key_height: int,
    padding: int,
) -> List[Key]:
    """Converts logical KeyDefs into absolute pixel-positioned Key rects.

    Keys are laid out row by row, left to right, with `padding` pixels of
    gap between adjacent keys (both horizontally and vertically). Keys
    with `width_units != 1.0` occupy proportionally more horizontal space.

    Args:
        layout: The logical layout produced by `build_layout`.
        origin_x: X pixel coordinate of the keyboard's top-left corner.
        origin_y: Y pixel coordinate of the keyboard's top-left corner.
        key_width: Base pixel width of a 1.0 width-unit key.
        key_height: Pixel height of every key (uniform across rows).
        padding: Pixel gap between adjacent keys.

    Returns:
        A list of Key objects with absolute pixel rectangles, ready for
        rendering and hit-testing.
    """
    keys: List[Key] = []
    rows: Dict[int, List[KeyDef]] = {}
    for kd in layout:
        rows.setdefault(kd.row, []).append(kd)

    for row_idx, row_keys in rows.items():
        row_keys.sort(key=lambda k: k.col)
        cursor_x = origin_x
        y = origin_y + row_idx * (key_height + padding)
        for kd in row_keys:
            w = int(key_width * kd.width_units) + int(padding * (kd.width_units - 1))
            keys.append(
                Key(label=kd.label, x=cursor_x, y=y, w=w, h=key_height,
                    is_special=kd.is_special)
            )
            cursor_x += w + padding

    return keys
