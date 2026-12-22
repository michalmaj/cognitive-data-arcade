"""Menu navigation model: row stepping, module jumps and the sidebar geometry."""

from __future__ import annotations

import pytest

from cognitive_data_arcade.data.lesson_catalogue import LESSONS
from cognitive_data_arcade.ui.menu_model import (
    SIDEBAR_BOTTOM,
    TOPBAR_H,
    clamp_row,
    item_at,
    jump_module,
    module_of_row,
    sidebar_layout,
    step_row,
)


def test_up_down_cross_module_boundaries_and_clamp() -> None:
    assert step_row(4, +1) == 5 and module_of_row(5) == 1
    assert step_row(0, -1) == 0 and step_row(30, +1) == 30


def test_jump_selects_first_incomplete_lesson() -> None:
    done = {7, 8}  # first two lessons of module 2
    assert LESSONS[7].num == 9  # Go/No-Go
    assert jump_module(0, +1, done) == 7
    assert jump_module(7, -1, set()) == 0
    assert jump_module(0, -1, set()) == 0 and jump_module(30, +1, set()) == 30


def test_jump_selects_first_row_when_all_complete() -> None:
    every = {lesson.num for lesson in LESSONS}
    assert jump_module(0, +1, every) == 5


def test_clamp_row() -> None:
    assert clamp_row(99) == 30 and clamp_row(-3) == 0 and clamp_row(None) == 0
    assert clamp_row(True) == 0 and clamp_row("4") == 0 and clamp_row(12) == 12


@pytest.mark.parametrize("expanded", range(6))
def test_layout_fits_without_scrolling(expanded: int) -> None:
    layout = sidebar_layout(expanded)
    assert [i.kind for i in layout].count("header") == 6
    assert [i.index for i in layout if i.kind == "lesson"] == [
        r for r, lesson in enumerate(LESSONS) if lesson.module_idx == expanded
    ]
    assert layout[0].rect.top == TOPBAR_H
    assert max(i.rect.bottom for i in layout) <= SIDEBAR_BOTTOM
    rects = [i.rect for i in layout]
    assert all(not a.colliderect(b) for k, a in enumerate(rects) for b in rects[k + 1 :])


def test_item_at_hits_rows_and_misses_gaps() -> None:
    layout = sidebar_layout(0)
    row3 = next(i for i in layout if i.kind == "lesson" and i.index == 3)
    assert item_at(layout, row3.rect.center) == row3
    run = next(i for i in layout if i.kind == "run_module")
    assert item_at(layout, (5, run.rect.top - 3)) is None  # margin gap
    assert item_at(layout, (-1, -1)) is None and item_at(layout, (500, 300)) is None
