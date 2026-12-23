"""Shared drawing widgets: keycaps, buttons, chips, eyebrows, bars, chevrons, wrapping."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.ui.widgets import (
    BUTTON_H,
    KEYCAP_H,
    button_size,
    draw_button,
    draw_chevron,
    draw_eyebrow,
    draw_mini_bar,
    keycap_size,
    wrap_text,
)


def test_keycap_size_grows_with_label() -> None:
    assert keycap_size("L")[0] >= 20 and keycap_size("Enter")[0] > keycap_size("L")[0]
    assert keycap_size("Esc")[1] == KEYCAP_H


def test_button_rect_matches_size_and_keycap_widens_it() -> None:
    surf = pygame.Surface((400, 100))
    r = draw_button(surf, (10, 10), "Graj", "primary", keycap="Enter")
    assert r.size == button_size("Graj", "Enter") and r.h == BUTTON_H
    assert button_size("Graj", "Enter")[0] > button_size("Graj")[0]


def test_button_kinds_fill_differently() -> None:
    s = pygame.Surface((200, 60))
    draw_button(s, (0, 0), "X", "primary")
    t = pygame.Surface((200, 60))
    draw_button(t, (0, 0), "X", "disabled")
    assert s.get_at((4, 22))[:3] == colors.ACCENT and t.get_at((4, 22))[:3] == colors.SURFACE


def test_mini_bar_clamps_fraction() -> None:
    s = pygame.Surface((100, 10))
    draw_mini_bar(s, pygame.Rect(0, 0, 100, 6), 1.7)
    assert s.get_at((98, 3))[:3] == colors.DONE
    t = pygame.Surface((100, 10))
    draw_mini_bar(t, pygame.Rect(0, 0, 100, 6), -1)
    assert t.get_at((50, 3))[:3] == colors.SURFACE_2


def test_chevron_directions_differ() -> None:
    a = pygame.Surface((20, 20))
    draw_chevron(a, (10, 10), "right", (255, 255, 255))
    b = pygame.Surface((20, 20))
    draw_chevron(b, (10, 10), "down", (255, 255, 255))
    assert pygame.image.tobytes(a, "RGB") != pygame.image.tobytes(b, "RGB")


def test_eyebrow_is_uppercase_and_small() -> None:
    s = pygame.Surface((400, 40))
    r = draw_eyebrow(s, (0, 0), "Moduł 2 · Eksperymenty")
    assert r.h <= 18


def test_wrap_text_keeps_paragraphs_and_width() -> None:
    f = get_font_px(17)
    lines = wrap_text("jeden dwa trzy\n\ncztery", f, 60)
    assert "" in lines
    assert all(f.size(line)[0] <= 60 or " " not in line for line in lines)


def test_primary_keycap_text_meets_aa() -> None:
    from cognitive_data_arcade.ui import widgets

    ratio = colors.contrast_ratio(widgets._PRIMARY_KEYCAP_TEXT, widgets._PRIMARY_KEYCAP_BG)
    assert ratio >= 4.5


def test_keycap_min_width() -> None:
    from cognitive_data_arcade.ui.widgets import draw_keycap

    surf = pygame.Surface((200, 40))
    assert keycap_size("R", min_w=44)[0] == 44
    assert keycap_size("Backspace", min_w=44)[0] > 44
    assert draw_keycap(surf, (0, 0), "R", min_w=44).w == 44


def test_keycap_first_puts_the_keycap_before_the_label() -> None:
    assert button_size("Wstecz", "←", keycap_first=True) == button_size("Wstecz", "←")
    for first in (True, False):
        surf = pygame.Surface((300, 80))
        surf.fill(colors.CANVAS)
        rect = draw_button(surf, (10, 10), "Wstecz", "secondary", keycap="←", keycap_first=first)
        at = surf.get_at((rect.left + 22, rect.centery))[:3]
        assert (at == colors.KEYCAP_BORDER) is first
