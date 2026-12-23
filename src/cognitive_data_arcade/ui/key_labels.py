"""Decide which key-binding labels are real keys and how to show them on a keycap.

Games describe their controls as ``(label, description)`` pairs. Some labels are
keys ("Esc", "← / →", "1-4"), others are mouse actions or phrases ("Klik na węzeł",
"kółko myszy"). Only real keys get a keycap on the how-to-play screen.
"""

from __future__ import annotations

import re

_ARROWS = frozenset("←→↑↓")
_DIGIT_RANGE = re.compile(r"\d-\d")
_SEPARATOR = re.compile(r"(\s*[/+]\s*)")

# Canonical spelling of every key name, keyed by its lowercase form.
_NAMES = {
    name.lower(): name
    for name in (
        "Esc",
        "Spacja",
        "Space",
        "Enter",
        "Tab",
        "Backspace",
        "Ctrl",
        "Shift",
        "Alt",
        *(f"F{n}" for n in range(1, 13)),
    )
}
_DIRECTIONS = {"left": "←", "right": "→", "up": "↑", "down": "↓"}


def _is_key_part(part: str) -> bool:
    if len(part) == 1:
        return True
    if _DIGIT_RANGE.fullmatch(part):
        return True
    if part and set(part) <= _ARROWS:
        return True
    return part.lower() in _NAMES or part.lower() in _DIRECTIONS


def is_key_label(label: str) -> bool:
    """True when every part of *label*, split on "/" or "+", is a key."""
    parts = [p.strip() for p in re.split(r"[/+]", label)]
    return all(_is_key_part(p) for p in parts)


def _display_part(part: str) -> str:
    low = part.lower()
    if low in _DIRECTIONS:
        return _DIRECTIONS[low]
    return _NAMES.get(low, part)


def display_key(label: str) -> str:
    """Normalise each key name in *label* (ESC → Esc, LEFT → ←), keeping separators."""
    pieces = _SEPARATOR.split(label)
    # Even indexes are key parts, odd indexes are the separators with their spacing.
    return "".join(p if i % 2 else _display_part(p) for i, p in enumerate(pieces))
