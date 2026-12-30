"""The shared phase bar of the module-3 lab games: layout, drawing and hit-testing."""

from __future__ import annotations

import pygame
import pytest

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.ui.phase_bar import (
    BAR_H,
    bar_layout,
    draw_phase_bar,
    finish_at,
    summary_lines,
    tab_at,
    tab_labels,
)

_NAMES = ("Eksploracja", "Zgadywanie", "Porównanie")


@pytest.fixture(autouse=True)
def _pg():
    pygame.init()
    yield


def test_tab_labels_use_the_lessons_letters() -> None:
    assert tab_labels(["Eksploracja", "Gra", "Sandbox"]) == [
        "A · Eksploracja",
        "B · Gra",
        "C · Sandbox",
    ]


def test_layout_fits_the_bar() -> None:
    layout = bar_layout(_NAMES)
    bar = pygame.Rect(0, 0, 1024, BAR_H)
    for rect in (layout.track, *layout.tabs, layout.finish):
        assert bar.contains(rect), rect
    assert not layout.track.colliderect(layout.finish)
    assert layout.finish.right == 1024 - 24


def test_tab_at_hits_each_drawn_tab() -> None:
    layout = bar_layout(_NAMES)
    for i, rect in enumerate(layout.tabs):
        assert tab_at(_NAMES, rect.center) == i
    assert tab_at(_NAMES, (layout.track.left - 5, BAR_H // 2)) is None
    assert tab_at(_NAMES, (layout.tabs[0].centerx, BAR_H + 10)) is None


def test_finish_at_hits_the_drawn_hint() -> None:
    layout = bar_layout(_NAMES)
    assert finish_at(_NAMES, layout.finish.center)
    assert not finish_at(_NAMES, layout.tabs[2].center)


def test_draw_marks_the_active_tab() -> None:
    surface = pygame.Surface((1024, 768))
    layout = draw_phase_bar(surface, _NAMES, 1)
    assert layout == bar_layout(_NAMES)
    probe = (layout.tabs[1].left + 4, layout.tabs[1].centery)
    assert tuple(surface.get_at(probe))[:3] == colors.ACCENT
    other = (layout.tabs[0].left + 4, layout.tabs[0].centery)
    assert tuple(surface.get_at(other))[:3] != colors.ACCENT
    assert tuple(surface.get_at((512, BAR_H - 1)))[:3] == colors.LINE


def test_summary_lines() -> None:
    assert summary_lines(125_000, 2) == ["Czas sesji: 2 min 5 s", "Odwiedzone fazy: 2 / 3"]


def test_title_bar_draws_title_and_finish_hint() -> None:
    from cognitive_data_arcade.ui.phase_bar import draw_title_bar, title_finish_at
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched

    with _patched():
        canvas = TracingCanvas(CANVAS_SIZE)
        rect = draw_title_bar(canvas, "Social Network Simulator")
    texts = [b.text for b in canvas.blits]
    assert "Social Network Simulator" in texts
    assert "zakończ" in texts
    assert rect.bottom <= BAR_H
    assert title_finish_at(rect.center)
    assert not title_finish_at((10, 10))
