"""The phase bar shared by the module-3 lab games.

A 48 px bar across the top of the screen: "←→ faza" on the left, the phases as centred
segmented tabs ("A · Eksploracja", …) and a clickable "Q zakończ" on the right. The
scenes keep their own state; this module only draws the bar and says what a point hits,
so a click lands on what is drawn.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import NamedTuple

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.ui.widgets import (
    draw_key_hint,
    draw_segmented,
    key_hint_size,
    segmented_layout,
)

BAR_H = 48
SUMMARY_HINT = "Naciśnij dowolny klawisz lub kliknij"

_W = 1024
_SIDE = 24
_LETTERS = "ABC"
_SWITCH_KEYS = ("←", "→")
_SWITCH_CAPTION = "faza"
_FINISH_KEYS = ("Q",)
_FINISH_CAPTION = "zakończ"
_TITLE_PX = 16


class BarLayout(NamedTuple):
    track: pygame.Rect
    tabs: list[pygame.Rect]
    finish: pygame.Rect


def tab_labels(names: Sequence[str]) -> list[str]:
    """The tab labels with the lessons' phase letters: "A · Eksploracja", …"""
    return [f"{letter} · {name}" for letter, name in zip(_LETTERS, names)]


def _switch_rect() -> pygame.Rect:
    w, h = key_hint_size(_SWITCH_KEYS, _SWITCH_CAPTION)
    return pygame.Rect(_SIDE, (BAR_H - h) // 2, w, h)


def bar_layout(names: Sequence[str]) -> BarLayout:
    """Where the bar's tabs and its "Q zakończ" hint are drawn."""
    labels = tab_labels(names)
    track, _ = segmented_layout(labels, (0, 0))
    track, tabs = segmented_layout(labels, ((_W - track.w) // 2, (BAR_H - track.h) // 2))
    w, h = key_hint_size(_FINISH_KEYS, _FINISH_CAPTION)
    finish = pygame.Rect(_W - _SIDE - w, (BAR_H - h) // 2, w, h)
    return BarLayout(track, tabs, finish)


def draw_phase_bar(surface: pygame.Surface, names: Sequence[str], active: int) -> BarLayout:
    """Draw the bar with phase *active* (0-based) selected; returns its layout."""
    layout = bar_layout(names)
    pygame.draw.rect(surface, colors.CANVAS, (0, 0, _W, BAR_H))
    pygame.draw.line(surface, colors.LINE, (0, BAR_H - 1), (_W - 1, BAR_H - 1))
    draw_key_hint(surface, _switch_rect().topleft, _SWITCH_KEYS, _SWITCH_CAPTION)
    draw_segmented(surface, layout.track, layout.tabs, tab_labels(names), active)
    draw_key_hint(surface, layout.finish.topleft, _FINISH_KEYS, _FINISH_CAPTION)
    return layout


def tab_at(names: Sequence[str], pos: tuple[int, int]) -> int | None:
    """The 0-based phase whose tab is under *pos*, or None."""
    for i, rect in enumerate(bar_layout(names).tabs):
        if rect.collidepoint(pos):
            return i
    return None


def finish_at(names: Sequence[str], pos: tuple[int, int]) -> bool:
    """Whether *pos* is on the "Q zakończ" hint."""
    return bar_layout(names).finish.collidepoint(pos)


def _finish_rect() -> pygame.Rect:
    w, h = key_hint_size(_FINISH_KEYS, _FINISH_CAPTION)
    return pygame.Rect(_W - _SIDE - w, (BAR_H - h) // 2, w, h)


def draw_title_bar(surface: pygame.Surface, title: str) -> pygame.Rect:
    """The bar of a lab with no phases: *title* on the left, "Q zakończ" on the right.

    Returns the rect of the "Q zakończ" hint, which `title_finish_at` hit-tests.
    """
    finish = _finish_rect()
    pygame.draw.rect(surface, colors.CANVAS, (0, 0, _W, BAR_H))
    pygame.draw.line(surface, colors.LINE, (0, BAR_H - 1), (_W - 1, BAR_H - 1))
    font = get_font_px(_TITLE_PX, "semibold")
    text = fit_text(font, title, finish.x - 2 * _SIDE)
    rendered = font.render(text, True, colors.TEXT)
    surface.blit(rendered, (_SIDE, (BAR_H - rendered.get_height()) // 2))
    draw_key_hint(surface, finish.topleft, _FINISH_KEYS, _FINISH_CAPTION)
    return finish


def title_finish_at(pos: tuple[int, int]) -> bool:
    """Whether *pos* is on the title bar's "Q zakończ" hint."""
    return _finish_rect().collidepoint(pos)


def summary_lines(elapsed_ms: int, visited: int) -> list[str]:
    """The summary panel's lines: the session time and how many phases were opened."""
    seconds = max(0, elapsed_ms) // 1000
    return [
        f"Czas sesji: {seconds // 60} min {seconds % 60} s",
        f"Odwiedzone fazy: {visited} / {len(_LETTERS)}",
    ]


def release_event() -> pygame.event.Event:
    """A motion with no button held: sent to the phase being closed, it ends any drag."""
    return pygame.event.Event(pygame.MOUSEMOTION, pos=(-1, -1), rel=(0, 0), buttons=(0,) * 3)
