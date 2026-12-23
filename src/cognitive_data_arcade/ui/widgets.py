"""Shared drawing widgets for redesigned screens (menu now, description screens in PR3).

Every ``draw_*`` function draws onto a surface and, where useful, returns the rect it
covered so callers can use it for hit-testing. Fonts are picked inside each function,
so callers never pass one.
"""

from __future__ import annotations

from typing import Literal

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px

RGB = tuple[int, int, int]
ButtonKind = Literal["primary", "secondary", "disabled"]

KEYCAP_H = 20
CHIP_H = 28
BUTTON_H = 44

_KEYCAP_PX = 12
_KEYCAP_PAD = 6
_KEYCAP_MIN_W = 20
_KEYCAP_RADIUS = 5
_BUTTON_PX = 16
_BUTTON_PAD = 22
_BUTTON_GAP = 10
_BUTTON_RADIUS = 9
_EYEBROW_PX = 12

# Keycap inside a primary button (spec: border #8f92f5, bg #5558e0). The spec text
# colour #e0e1ff gives 4.25:1 on that bg, below AA for 12 px text; TEXT gives 4.85:1.
_PRIMARY_KEYCAP_BORDER = (143, 146, 245)
_PRIMARY_KEYCAP_TEXT = colors.TEXT
_PRIMARY_KEYCAP_BG = (85, 88, 224)


def keycap_size(label: str, min_w: int = _KEYCAP_MIN_W) -> tuple[int, int]:
    """Size of a keycap showing *label*: 12 px text, 6 px padding, at least *min_w* wide."""
    text_w = get_font_px(_KEYCAP_PX).size(label)[0]
    return max(min_w, text_w + 2 * _KEYCAP_PAD), KEYCAP_H


def _draw_keycap(
    surface: pygame.Surface,
    pos: tuple[int, int],
    label: str,
    bg: RGB,
    border: RGB,
    fg: RGB,
    min_w: int = _KEYCAP_MIN_W,
) -> pygame.Rect:
    rect = pygame.Rect(pos, keycap_size(label, min_w))
    pygame.draw.rect(surface, bg, rect, border_radius=_KEYCAP_RADIUS)
    pygame.draw.rect(surface, border, rect, 1, border_radius=_KEYCAP_RADIUS)
    # A 2 px bottom edge gives the key its "pressable" depth.
    pygame.draw.line(
        surface,
        border,
        (rect.left + _KEYCAP_RADIUS // 2, rect.bottom - 2),
        (rect.right - 1 - _KEYCAP_RADIUS // 2, rect.bottom - 2),
    )
    text = get_font_px(_KEYCAP_PX).render(label, True, fg)
    surface.blit(text, text.get_rect(center=(rect.centerx, rect.centery - 1)))
    return rect


def draw_keycap(
    surface: pygame.Surface,
    pos: tuple[int, int],
    label: str,
    *,
    primary: bool = False,
    min_w: int = _KEYCAP_MIN_W,
) -> pygame.Rect:
    """Draw a keycap with its top-left corner at *pos*; *primary* is the on-accent style."""
    if primary:
        return _draw_keycap(
            surface,
            pos,
            label,
            _PRIMARY_KEYCAP_BG,
            _PRIMARY_KEYCAP_BORDER,
            _PRIMARY_KEYCAP_TEXT,
            min_w,
        )
    return _draw_keycap(
        surface, pos, label, colors.SURFACE, colors.KEYCAP_BORDER, colors.TEXT, min_w
    )


def button_size(
    label: str, keycap: str | None = None, *, keycap_first: bool = False
) -> tuple[int, int]:
    """Size of a button: 16 px Medium label, 22 px padding, optional keycap 10 px away.

    *keycap_first* only moves the keycap before the label; the width is the same.
    """
    width = get_font_px(_BUTTON_PX, "medium").size(label)[0] + 2 * _BUTTON_PAD
    if keycap is not None:
        width += _BUTTON_GAP + keycap_size(keycap)[0]
    return width, BUTTON_H


def draw_button(
    surface: pygame.Surface,
    pos: tuple[int, int],
    label: str,
    kind: ButtonKind,
    keycap: str | None = None,
    *,
    keycap_first: bool = False,
) -> pygame.Rect:
    """Draw a primary, secondary or disabled button with its top-left corner at *pos*.

    With *keycap_first* the keycap comes before the label ("← Back").
    """
    rect = pygame.Rect(pos, button_size(label, keycap))
    if kind == "primary":
        pygame.draw.rect(surface, colors.ACCENT, rect, border_radius=_BUTTON_RADIUS)
        fg = colors.TEXT
    else:
        pygame.draw.rect(surface, colors.SURFACE, rect, border_radius=_BUTTON_RADIUS)
        pygame.draw.rect(surface, colors.LINE, rect, 1, border_radius=_BUTTON_RADIUS)
        fg = colors.ACCENT_LIGHT if kind == "secondary" else colors.TEXT_3
    text = get_font_px(_BUTTON_PX, "medium").render(label, True, fg)
    x = rect.left + _BUTTON_PAD
    if keycap is not None and keycap_first:
        kx = x
        x += keycap_size(keycap)[0] + _BUTTON_GAP
    else:
        kx = x + text.get_width() + _BUTTON_GAP
    surface.blit(text, (x, rect.centery - text.get_height() // 2))
    if keycap is not None:
        ky = rect.centery - KEYCAP_H // 2
        if kind == "primary":
            draw_keycap(surface, (kx, ky), keycap, primary=True)
        elif kind == "secondary":
            draw_keycap(surface, (kx, ky), keycap)
        else:
            _draw_keycap(
                surface, (kx, ky), keycap, colors.SURFACE, colors.KEYCAP_BORDER, colors.TEXT_3
            )
    return rect


def draw_chip(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """Draw an empty pill (SURFACE fill, LINE border); the caller draws its content."""
    radius = CHIP_H // 2
    pygame.draw.rect(surface, colors.SURFACE, rect, border_radius=radius)
    pygame.draw.rect(surface, colors.LINE, rect, 1, border_radius=radius)


def draw_eyebrow(
    surface: pygame.Surface, pos: tuple[int, int], text: str, color: RGB = colors.TEXT_3
) -> pygame.Rect:
    """Draw *text* uppercased in 12 px Medium with its top-left corner at *pos*."""
    rendered = get_font_px(_EYEBROW_PX, "medium").render(text.upper(), True, color)
    return surface.blit(rendered, pos)


def draw_mini_bar(
    surface: pygame.Surface, rect: pygame.Rect, fraction: float, fill: RGB = colors.DONE
) -> None:
    """Draw a rounded progress track filled to *fraction* (clamped to 0..1)."""
    fraction = min(1.0, max(0.0, fraction))
    radius = rect.h // 2
    pygame.draw.rect(surface, colors.SURFACE_2, rect, border_radius=radius)
    fill_w = round(rect.w * fraction)
    if fill_w > 0:
        filled = pygame.Rect(rect.left, rect.top, max(fill_w, rect.h), rect.h)
        filled.w = min(filled.w, rect.w)
        pygame.draw.rect(surface, fill, filled, border_radius=radius)


def draw_chevron(
    surface: pygame.Surface,
    center: tuple[int, int],
    direction: Literal["right", "down"],
    color: RGB,
    size: int = 5,
) -> pygame.Rect:
    """Draw a 2 px chevron (▸ collapsed, ▾ expanded) centred on *center*."""
    cx, cy = center
    half = size // 2
    if direction == "right":
        points = [(cx - half, cy - size), (cx + half, cy), (cx - half, cy + size)]
    else:
        points = [(cx - size, cy - half), (cx, cy + half), (cx + size, cy - half)]
    return pygame.draw.lines(surface, color, False, points, 2)


def draw_hamburger(surface: pygame.Surface, rect: pygame.Rect, color: RGB) -> None:
    """Draw three 2 px horizontal lines spread over *rect* (the ☰ glyph)."""
    for i in range(3):
        y = rect.top + round(i * (rect.h - 2) / 2)
        pygame.draw.line(surface, color, (rect.left, y), (rect.right - 1, y), 2)


def wrap_text(text: str, font: pygame.font.Font, max_w: int) -> list[str]:
    """Greedy word wrap; each "\\n" starts a new paragraph and a blank line stays blank."""
    lines: list[str] = []
    for para in text.split("\n"):
        if not para.strip():
            lines.append("")
            continue
        words = para.split()
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if font.size(candidate)[0] <= max_w:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
    return lines
