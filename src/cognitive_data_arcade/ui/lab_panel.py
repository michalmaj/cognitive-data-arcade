"""Panels, stat rows and footers shared by the phases of module 3's lab games.

Each phase draws on a 1024×720 area under the phase bar: a SURFACE parameter column or
cards with an eyebrow, statistics as label / value rows, and a footer of key hints that
never overlaps a control.
"""

from __future__ import annotations

from collections.abc import Sequence

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.ui.widgets import KeyItem, draw_eyebrow, draw_key_hints

AREA_W, AREA_H = 1024, 720
PAD = 24
FOOTER_Y = AREA_H - 24  # the footer row's centre
ROW_H = 28
EYEBROW_GAP = 26  # from an eyebrow's top to the first line under it

_ROW_PX = 15
_KEY_VALUE_PX = 28
_CARD_RADIUS = 8
_CARD_BAR_H = 4
_MINUS = "−"


def draw_column(surface: pygame.Surface, rect: pygame.Rect, eyebrow: str) -> int:
    """A SURFACE column with *eyebrow* at its top; returns the y under the eyebrow."""
    pygame.draw.rect(surface, colors.SURFACE, rect)
    draw_eyebrow(surface, (rect.x + PAD, rect.y + PAD), eyebrow)
    return rect.y + PAD + EYEBROW_GAP


def draw_card(
    surface: pygame.Surface,
    rect: pygame.Rect,
    eyebrow: str,
    bar: colors.RGB | None = None,
) -> int:
    """A rounded SURFACE card, an optional 4 px top bar and *eyebrow*; returns the y under it."""
    pygame.draw.rect(surface, colors.SURFACE, rect, border_radius=_CARD_RADIUS)
    pygame.draw.rect(surface, colors.LINE, rect, 1, border_radius=_CARD_RADIUS)
    if bar is not None:
        pygame.draw.rect(
            surface,
            bar,
            (rect.x, rect.y, rect.w, _CARD_BAR_H),
            border_top_left_radius=_CARD_RADIUS,
            border_top_right_radius=_CARD_RADIUS,
        )
    top = rect.y + 16 + (_CARD_BAR_H if bar is not None else 0)
    draw_eyebrow(surface, (rect.x + 16, top), eyebrow)
    return top + EYEBROW_GAP


def draw_stat_row(
    surface: pygame.Surface,
    x: int,
    right: int,
    y: int,
    label: str,
    value: str,
    value_color: colors.RGB = colors.TEXT,
) -> pygame.Rect:
    """A TEXT_2 label at *x* and its value right-aligned at *right*; returns the row rect."""
    font = get_font_px(_ROW_PX)
    surface.blit(font.render(label, True, colors.TEXT_2), (x, y))
    rendered = get_font_px(_ROW_PX, "medium").render(value, True, value_color)
    surface.blit(rendered, (right - rendered.get_width(), y))
    return pygame.Rect(x, y, right - x, font.get_height())


def draw_key_value(
    surface: pygame.Surface, pos: tuple[int, int], value: str, color: colors.RGB = colors.TEXT
) -> pygame.Rect:
    """A phase's key value in 28 px SemiBold; returns its rect."""
    rendered = get_font_px(_KEY_VALUE_PX, "semibold").render(value, True, color)
    return surface.blit(rendered, pos)


def draw_footer(surface: pygame.Surface, center_x: int, items: Sequence[KeyItem]) -> None:
    """The phase's key hints, centred on *center_x* on the footer row."""
    draw_key_hints(surface, (center_x, FOOTER_Y), items)


def scroll_thumb(
    track: pygame.Rect, view_h: int, content_h: int, scroll: int
) -> pygame.Rect | None:
    """The scrollbar thumb inside *track* for a *view_h* window on *content_h* of content.

    None when everything fits. The thumb touches the track's top at scroll 0 and its
    bottom at the end.
    """
    max_scroll = content_h - view_h
    if max_scroll <= 0:
        return None
    thumb_h = max(24, track.h * view_h // content_h)
    top = track.top + round((track.h - thumb_h) * min(max(scroll, 0), max_scroll) / max_scroll)
    return pygame.Rect(track.x, top, track.w, thumb_h)


def draw_scrollbar(
    surface: pygame.Surface, track: pygame.Rect, view_h: int, content_h: int, scroll: int
) -> None:
    """A SURFACE_2 track with a TEXT_3 thumb; nothing when the content fits."""
    thumb = scroll_thumb(track, view_h, content_h, scroll)
    if thumb is None:
        return
    radius = track.w // 2
    pygame.draw.rect(surface, colors.SURFACE_2, track, border_radius=radius)
    pygame.draw.rect(surface, colors.TEXT_3, thumb, border_radius=radius)


def fmt_signed(value: float, digits: int = 1, suffix: str = "") -> str:
    """A number with its sign, a typographic minus and *suffix*: "+0.4 ms", "−1.25"."""
    text = f"{abs(value):.{digits}f}"
    zero = float(text) == 0.0
    sign = "+" if value >= 0 or zero else _MINUS
    return f"{sign}{text}{suffix}"


def fmt_minus(value: float, digits: int = 2) -> str:
    """A number with a typographic minus when negative and no plus: "0.31", "−0.42"."""
    text = f"{abs(value):.{digits}f}"
    return f"{_MINUS}{text}" if value < 0 and float(text) != 0.0 else text
