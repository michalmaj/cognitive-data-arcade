"""The shared session list: scrolling, row geometry, hit areas and row colours."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.ui.session_list import (
    LIST_BOTTOM,
    LIST_TOP,
    ROW_H,
    Column,
    capacity,
    draw_session_list,
    hit_row,
    row_rect,
    scroll_to,
)


def test_capacity_counts_whole_rows() -> None:
    assert capacity() == (LIST_BOTTOM - LIST_TOP) // ROW_H


def test_scroll_to_keeps_the_selection_in_view() -> None:
    cap = capacity()
    assert scroll_to(0, 0, 13) == 0
    assert scroll_to(cap, 0, 13) == 1
    assert scroll_to(12, 0, 13) == 13 - cap
    assert scroll_to(2, 3, 13) == 2
    assert scroll_to(5, 3, 13) == 3
    assert scroll_to(0, 0, 0) == 0
    for n in (1, 5, 13, 40):
        for sel in range(n):
            for first in range(n):
                f = scroll_to(sel, first, n)
                assert f <= sel < f + cap
                assert 0 <= f <= max(0, n - cap)


def test_rows_lie_inside_the_list_area() -> None:
    for i in range(capacity()):
        r = row_rect(i)
        assert r.top >= LIST_TOP and r.bottom <= LIST_BOTTOM
        assert (r.x, r.w) == (24, 976)


def test_hit_row_maps_a_click_to_the_visible_session() -> None:
    assert hit_row(row_rect(0).center, 3, 13) == 3
    assert hit_row(row_rect(2).center, 3, 13) == 5
    assert hit_row((10, row_rect(0).centery), 3, 13) is None
    assert hit_row(row_rect(5).center, 0, 3) is None
    assert hit_row((512, LIST_TOP - 10), 0, 13) is None


def test_selected_row_is_accent_bg_and_the_others_surface() -> None:
    pygame.init()
    surf = pygame.Surface((1024, 768))
    rows = [["2026-01-01"], ["2026-01-02"]]
    bins = [[0.5] * 8, [0.5] * 8]
    draw_session_list(surf, [Column("Data", 40)], rows, bins, selected=1, first=0)
    assert tuple(surf.get_at(row_rect(1).center))[:3] == colors.ACCENT_BG
    assert tuple(surf.get_at(row_rect(0).center))[:3] == colors.SURFACE
