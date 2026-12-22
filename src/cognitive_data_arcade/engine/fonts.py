"""Font loading utility: bundled Inter (Regular / Medium / SemiBold) for crisp text.

Two APIs:

* ``get_font(size)`` / ``get_font_medium(size)`` — the legacy API used by every
  existing scene. Its nominal sizes were calibrated for an older, taller font, so they
  are mapped to readable pixel sizes with ``legacy_px``: ``max(13, round(size * 0.72) + 2)``.
  Nominal sizes of ``HEADING_NOMINAL`` (26) or more render SemiBold so headings and
  big numbers get weight without touching their callers.
* ``get_font_px(px, weight)`` — exact pixel size and explicit weight, for screens laid
  out in pixels (the redesigned menu and description screens).

If a weight's file is missing the Regular file is used; if that is missing too, a
system font is used.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import pygame

from cognitive_data_arcade.engine.assets import assets_dir

FontWeight = Literal["regular", "medium", "semibold"]

MIN_LEGACY_PX = 13
HEADING_NOMINAL = 26
_LEGACY_SCALE = 0.72
_LEGACY_BOOST = 2

_FONT_DIR: Path = assets_dir() / "fonts"
_FILES: dict[FontWeight, str] = {
    "regular": "Inter-Regular.ttf",
    "medium": "Inter-Medium.ttf",
    "semibold": "Inter-SemiBold.ttf",
}

_FALLBACK_CANDIDATES = [
    "dejavusans",
    "arialunicode",
    "arial",
    "helveticaneue",
    "liberationsans",
    "notosans",
    "freesans",
    "droidsans",
]

_cache: dict[tuple[int, FontWeight], pygame.font.Font] = {}


def legacy_px(size: int) -> int:
    """Pixel size for a legacy nominal *size*: ``max(13, round(size * 0.72) + 2)``."""
    return max(MIN_LEGACY_PX, round(size * _LEGACY_SCALE) + _LEGACY_BOOST)


def font_file(weight: FontWeight) -> Path:
    """Path of the bundled Inter file for *weight* (it may not exist)."""
    return _FONT_DIR / _FILES[weight]


def get_font(size: int) -> pygame.font.Font:
    """Legacy API: Inter Regular (SemiBold from nominal 26) at ``legacy_px(size)``."""
    weight: FontWeight = "semibold" if size >= HEADING_NOMINAL else "regular"
    return get_font_px(legacy_px(size), weight)


def get_font_medium(size: int) -> pygame.font.Font:
    """Legacy API: Inter Medium (SemiBold from nominal 26) at ``legacy_px(size)``."""
    weight: FontWeight = "semibold" if size >= HEADING_NOMINAL else "medium"
    return get_font_px(legacy_px(size), weight)


def get_font_px(px: int, weight: FontWeight = "regular") -> pygame.font.Font:
    """Inter at exactly *px* pixels in *weight*, cached per (px, weight)."""
    pygame.font.init()
    key = (px, weight)
    cached = _cache.get(key)
    if cached is not None:
        try:
            cached.size("a")  # raises if pygame was quit since the font was made
            return cached
        except Exception:
            _cache.clear()
    font = _load(px, weight)
    _cache[key] = font
    return font


def reset() -> None:
    """Clear the font cache. Call after pygame.quit() to avoid dangling C pointers."""
    _cache.clear()


def _load(px: int, weight: FontWeight) -> pygame.font.Font:
    for path in (font_file(weight), font_file("regular")):
        if path.exists():
            # Resolve pygame.font.Font at call time so tools can wrap it.
            return pygame.font.Font(str(path), px)
    return _load_system_font(px)


def _load_system_font(size: int) -> pygame.font.Font:
    pygame.font.init()
    avail = frozenset(pygame.font.get_fonts())
    for candidate in [c.replace(" ", "").lower() for c in _FALLBACK_CANDIDATES]:
        if candidate in avail:
            return pygame.font.SysFont(candidate, size)
    return pygame.font.SysFont(None, size)


def fit_text(font: pygame.font.Font, text: str, max_w: int) -> str:
    """Return *text*, or its longest prefix plus an ellipsis that fits in *max_w* pixels."""
    if font.size(text)[0] <= max_w:
        return text
    while text and font.size(text.rstrip() + "…")[0] > max_w:
        text = text[:-1]
    return text.rstrip() + "…"
