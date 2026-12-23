"""Main-menu navigation model and sidebar geometry (no drawing).

The sidebar is a folder tree: six module headers, each of which can be expanded
or collapsed on its own to show its lesson rows. Focus is either a module header
or a lesson row (``LESSONS`` index, 0..30, in course order). Geometry of tree
items is in tree-content pixels (the first item starts at 0); ``screen_rect``
turns it into screen space for a given scroll offset.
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
STRIP_H = 36
TREE_TOP = TOPBAR_H + STRIP_H  # 100
TREE_H = SIDEBAR_BOTTOM - TREE_TOP  # 632
HEADER_H = 54
ROW_H = 40
ROW_INDENT = 56

# Old single-expansion sidebar, still used by menu.py until the tree replaces it.
RUN_MARGIN = 12
RUN_H = 36
_RUN_X = 18

ALL_MODULES: frozenset[int] = frozenset(range(len(MODULES)))

_LAST_ROW = len(LESSONS) - 1
_FIRST_ROW: tuple[int, ...] = tuple(LESSONS.index(m.lessons[0]) for m in MODULES)

FocusKind = Literal["module", "lesson"]


def module_of_row(row: int) -> int:
    """Index of the module that holds lesson row *row*."""
    return LESSONS[row].module_idx


def clamp_row(row: object) -> int:
    """A valid row from a possibly stale value: non-ints become 0, ints are clamped."""
    if not isinstance(row, int) or isinstance(row, bool):
        return 0
    return min(_LAST_ROW, max(0, row))


@dataclass(frozen=True)
class Focus:
    """What the keyboard selection points at: a module header or a lesson row."""

    kind: FocusKind
    index: int  # module idx for "module", LESSONS row for "lesson"


@dataclass(frozen=True)
class TreeItem:
    """One visible line of the tree, positioned in tree-content pixels."""

    kind: FocusKind
    index: int
    top: int
    height: int

    @property
    def focus(self) -> Focus:
        return Focus(self.kind, self.index)


def sanitize_expanded(value: object) -> frozenset[int] | None:
    """Valid module indices from a stored value; None when nothing usable was stored."""
    if not isinstance(value, list):
        return None
    return frozenset(
        v for v in value if isinstance(v, int) and not isinstance(v, bool) and v in ALL_MODULES
    )


def tree_items(expanded: frozenset[int]) -> list[TreeItem]:
    """Every module header, each followed by its lesson rows when it is expanded."""
    items: list[TreeItem] = []
    top = 0
    for module in MODULES:
        items.append(TreeItem("module", module.idx, top, HEADER_H))
        top += HEADER_H
        if module.idx not in expanded:
            continue
        first = _FIRST_ROW[module.idx]
        for offset in range(len(module.lessons)):
            items.append(TreeItem("lesson", first + offset, top, ROW_H))
            top += ROW_H
    return items


def content_height(items: list[TreeItem]) -> int:
    """Total height of the tree content in pixels."""
    return sum(item.height for item in items)


def item_for(items: list[TreeItem], focus: Focus) -> TreeItem | None:
    """The visible item for *focus*, or None when it is hidden."""
    for item in items:
        if item.kind == focus.kind and item.index == focus.index:
            return item
    return None


def visible_focus(focus: Focus, expanded: frozenset[int]) -> Focus:
    """*focus*, or its module header when it is a lesson inside a collapsed module."""
    if focus.kind == "lesson":
        module_idx = module_of_row(focus.index)
        if module_idx not in expanded:
            return Focus("module", module_idx)
    return focus


def step_focus(items: list[TreeItem], focus: Focus, delta: int) -> Focus:
    """Move *delta* visible items up or down (↑/↓), clamped at both ends."""
    foci = [item.focus for item in items]
    pos = foci.index(focus) if focus in foci else 0
    return foci[min(len(foci) - 1, max(0, pos + delta))]


def press_right(focus: Focus, expanded: frozenset[int]) -> tuple[Focus, frozenset[int]]:
    """→ like a file tree: expand a collapsed module, else step into its first lesson."""
    if focus.kind != "module":
        return focus, expanded
    if focus.index not in expanded:
        return focus, expanded | {focus.index}
    return Focus("lesson", _FIRST_ROW[focus.index]), expanded


def press_left(focus: Focus, expanded: frozenset[int]) -> tuple[Focus, frozenset[int]]:
    """← like a file tree: from a lesson go to its module, from a module collapse it."""
    if focus.kind == "lesson":
        return Focus("module", module_of_row(focus.index)), expanded
    return focus, expanded - {focus.index}


def scroll_to_show(top: int, height: int, scroll: int, view_h: int = TREE_H) -> int:
    """The smallest scroll change that brings the item [top, top+height) into view."""
    if top < scroll:
        return top
    if top + height > scroll + view_h:
        return top + height - view_h
    return scroll


def centred_scroll(top: int, height: int, total: int, view_h: int = TREE_H) -> int:
    """Scroll that centres the item in the view, clamped to the content."""
    wanted = top + height // 2 - view_h // 2
    return min(max(0, total - view_h), max(0, wanted))


def screen_rect(item: TreeItem, scroll: int) -> pygame.Rect:
    """Where *item* is on screen for the given scroll offset."""
    return pygame.Rect(0, TREE_TOP + item.top - scroll, SIDEBAR_W, item.height)


def item_at(items: list[TreeItem], scroll: int, pos: tuple[int, int]) -> TreeItem | None:
    """The tree item under *pos*, or None outside the tree viewport or below the last item."""
    x, y = pos
    if not (0 <= x < SIDEBAR_W and TREE_TOP <= y < SIDEBAR_BOTTOM):
        return None
    content_y = y - TREE_TOP + scroll
    for item in items:
        if item.top <= content_y < item.top + item.height:
            return item
    return None


# --- Old single-expansion sidebar (removed once menu.py draws the tree) ---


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
    """One clickable element of the old sidebar."""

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


def sidebar_item_at(layout: list[SidebarItem], pos: tuple[int, int]) -> SidebarItem | None:
    """The old sidebar item under *pos*, or None for gaps and points outside the sidebar."""
    for item in layout:
        if item.rect.collidepoint(pos):
            return item
    return None
