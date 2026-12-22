"""Main-menu navigation model and sidebar geometry (no drawing).

Rows index ``LESSONS`` (0..30) in course order. The sidebar shows all six module
headers; only the module that holds the selected row is expanded, followed by its
"run the whole module" button, so the list always fits without scrolling.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from typing import Literal

import pygame

from cognitive_data_arcade.data.lesson_catalogue import LESSONS, MODULES

TOPBAR_H = 64
HINTBAR_H = 36
SIDEBAR_W = 340
SIDEBAR_BOTTOM = 768 - HINTBAR_H  # 732
HEADER_H = 54
ROW_H = 40
RUN_MARGIN = 12
RUN_H = 36
ROW_INDENT = 56
_RUN_X = 18

_LAST_ROW = len(LESSONS) - 1
_FIRST_ROW: tuple[int, ...] = tuple(LESSONS.index(m.lessons[0]) for m in MODULES)


def module_of_row(row: int) -> int:
    """Index of the module that holds lesson row *row*."""
    return LESSONS[row].module_idx


def clamp_row(row: object) -> int:
    """A valid row from a possibly stale value: non-ints become 0, ints are clamped."""
    if not isinstance(row, int) or isinstance(row, bool):
        return 0
    return min(_LAST_ROW, max(0, row))


def step_row(row: int, delta: int) -> int:
    """Move the selection by *delta* rows (↑/↓), crossing modules, clamped to the list."""
    return clamp_row(row + delta)


def first_row_of_module(module_idx: int, completed: Collection[int]) -> int:
    """Row of the module's first incomplete lesson, or its first lesson if all are done."""
    first = _FIRST_ROW[module_idx]
    for offset, lesson in enumerate(MODULES[module_idx].lessons):
        if lesson.num not in completed:
            return first + offset
    return first


def jump_module(row: int, delta: int, completed: Collection[int]) -> int:
    """Jump to the previous/next module (←/→); at either end the row stays put."""
    target = module_of_row(row) + delta
    if not 0 <= target < len(MODULES):
        return row
    return first_row_of_module(target, completed)


@dataclass(frozen=True)
class SidebarItem:
    """One clickable element of the sidebar."""

    kind: Literal["header", "lesson", "run_module"]
    index: int  # module idx for header / run_module, LESSONS row for lesson
    rect: pygame.Rect


def sidebar_layout(expanded_module: int) -> list[SidebarItem]:
    """Headers of all modules, with *expanded_module*'s rows and run button under its header."""
    items: list[SidebarItem] = []
    y = TOPBAR_H
    for module in MODULES:
        items.append(SidebarItem("header", module.idx, pygame.Rect(0, y, SIDEBAR_W, HEADER_H)))
        y += HEADER_H
        if module.idx != expanded_module:
            continue
        first = _FIRST_ROW[module.idx]
        for offset in range(len(module.lessons)):
            items.append(SidebarItem("lesson", first + offset, pygame.Rect(0, y, SIDEBAR_W, ROW_H)))
            y += ROW_H
        y += RUN_MARGIN
        run_rect = pygame.Rect(_RUN_X, y, SIDEBAR_W - 2 * _RUN_X, RUN_H)
        items.append(SidebarItem("run_module", module.idx, run_rect))
        y += RUN_H + RUN_MARGIN
    return items


def item_at(layout: list[SidebarItem], pos: tuple[int, int]) -> SidebarItem | None:
    """The sidebar item under *pos*, or None for gaps and points outside the sidebar."""
    for item in layout:
        if item.rect.collidepoint(pos):
            return item
    return None
