"""Shared session list for the session pickers (Reaction Time and Stroop).

The list shows one row per saved session under eyebrow column headings, with a mini
histogram of reaction times on the right. Only the rows that fit between LIST_TOP and
LIST_BOTTOM are drawn; *first* is the index of the topmost visible session and
`scroll_to` moves it so the selected row stays in view. Drawing and hit-testing use
the same `row_rect`, so a click always lands on the row that is drawn there.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.ui.widgets import draw_eyebrow

LIST_TOP = 120
ROW_H = 56
LIST_BOTTOM = 700
HEADING_Y = 96

_ROW_X = 24
_ROW_W = 976
_ROW_GAP = 6
_RADIUS = 8
_BAR = 3
_CELL_PX = 14
_N_BINS = 8
_BIN_W = 5
_BIN_GAP = 2
_HIST_W = _N_BINS * (_BIN_W + _BIN_GAP) - _BIN_GAP
_HIST_PAD = 20
_SCROLL_X = _ROW_X + _ROW_W + 8
_SCROLL_W = 3

# Left edge of the mini histogram, for the "distribution" column heading.
HIST_X = _ROW_X + _ROW_W - _HIST_PAD - _HIST_W


@dataclass(frozen=True)
class Column:
    """A column of the list: its eyebrow heading and the x of its left edge."""

    heading: str
    x: int


def capacity() -> int:
    """How many rows fit between LIST_TOP and LIST_BOTTOM."""
    return (LIST_BOTTOM - LIST_TOP) // ROW_H


def scroll_to(selected: int, first: int, n_rows: int) -> int:
    """The first visible index after moving the view the least to show *selected*."""
    cap = capacity()
    if selected < first:
        first = selected
    elif selected >= first + cap:
        first = selected - cap + 1
    return max(0, min(first, n_rows - cap))


def row_rect(visible_idx: int) -> pygame.Rect:
    """The rect of the *visible_idx*-th visible row (0 is the topmost one shown)."""
    return pygame.Rect(_ROW_X, LIST_TOP + visible_idx * ROW_H, _ROW_W, ROW_H - _ROW_GAP)


def _visible(first: int, n_rows: int) -> range:
    return range(max(0, min(capacity(), n_rows - first)))


def hit_row(pos: tuple[int, int], first: int, n_rows: int) -> int | None:
    """The index of the session whose drawn row contains *pos*, or None."""
    for i in _visible(first, n_rows):
        if row_rect(i).collidepoint(pos):
            return first + i
    return None


def _draw_histogram(surface: pygame.Surface, rect: pygame.Rect, bins: Sequence[float]) -> None:
    area_h = rect.h - 16
    bottom = rect.y + 8 + area_h
    for j, height in enumerate(bins[:_N_BINS]):
        bh = max(2, int(area_h * height))
        x = HIST_X + j * (_BIN_W + _BIN_GAP)
        pygame.draw.rect(surface, colors.ACCENT_LIGHT, (x, bottom - bh, _BIN_W, bh))


def _draw_scrollbar(surface: pygame.Surface, first: int, n_rows: int) -> None:
    cap = capacity()
    if n_rows <= cap:
        return
    track_h = LIST_BOTTOM - LIST_TOP - _ROW_GAP
    pygame.draw.rect(surface, colors.LINE, (_SCROLL_X, LIST_TOP, _SCROLL_W, track_h))
    thumb_h = max(24, track_h * cap // n_rows)
    thumb_y = LIST_TOP + (track_h - thumb_h) * first // (n_rows - cap)
    pygame.draw.rect(surface, colors.TEXT_3, (_SCROLL_X, thumb_y, _SCROLL_W, thumb_h))


def draw_session_list(
    surface: pygame.Surface,
    columns: Sequence[Column],
    rows: Sequence[Sequence[str]],
    bins: Sequence[Sequence[float]],
    selected: int,
    first: int,
) -> None:
    """Draw the column headings and the visible rows, starting at session *first*.

    ``rows[i]`` holds the cell texts of session *i*, one per column from the left (the
    first one is the date, drawn in TEXT_2); a column without a cell, such as the
    distribution column, only gets its heading. ``bins[i]`` are the session's
    histogram heights in 0..1.
    """
    for column in columns:
        draw_eyebrow(surface, (column.x, HEADING_Y), column.heading)
    font = get_font_px(_CELL_PX)
    for i in _visible(first, len(rows)):
        idx = first + i
        rect = row_rect(i)
        active = idx == selected
        pygame.draw.rect(
            surface, colors.ACCENT_BG if active else colors.SURFACE, rect, border_radius=_RADIUS
        )
        if active:
            pygame.draw.rect(surface, colors.ACCENT, (rect.x, rect.y, _BAR, rect.h))
        cells = rows[idx]
        for c, (column, text) in enumerate(zip(columns, cells, strict=False)):
            limit = (columns[c + 1].x if c + 1 < len(columns) else HIST_X) - column.x - 12
            color = colors.TEXT_2 if c == 0 else colors.TEXT
            cell = font.render(fit_text(font, text, limit), True, color)
            surface.blit(cell, (column.x, rect.centery - cell.get_height() // 2))
        if idx < len(bins):
            _draw_histogram(surface, rect, bins[idx])
    _draw_scrollbar(surface, first, len(rows))
