"""Main-menu folder-tree model: visible items, focus moves, scrolling, hit-testing."""

from __future__ import annotations

from cognitive_data_arcade.ui.menu_model import (
    ALL_MODULES,
    TREE_H,
    Focus,
    centred_scroll,
    clamp_row,
    content_height,
    item_at,
    item_for,
    press_left,
    press_right,
    sanitize_expanded,
    screen_rect,
    scroll_to_show,
    step_focus,
    tree_items,
    visible_focus,
)


def test_tree_items_lists_headers_and_expanded_rows() -> None:
    items = tree_items(frozenset({1}))
    assert [i.kind for i in items].count("module") == 6
    assert [i.index for i in items if i.kind == "lesson"] == [5, 6, 7, 8, 9, 10]
    assert items[0].top == 0 and content_height(items) == 6 * 54 + 6 * 40
    assert content_height(tree_items(ALL_MODULES)) == 1564


def test_sanitize_expanded() -> None:
    assert sanitize_expanded(None) is None and sanitize_expanded("abc") is None
    assert sanitize_expanded({"a": 1}) is None
    assert sanitize_expanded([1, 1, 9, -1, True, "2", 3]) == frozenset({1, 3})
    assert sanitize_expanded([]) == frozenset()


def test_step_focus_walks_visible_items_and_clamps() -> None:
    items = tree_items(frozenset({0}))
    assert step_focus(items, Focus("module", 0), +1) == Focus("lesson", 0)
    assert step_focus(items, Focus("lesson", 4), +1) == Focus("module", 1)
    assert step_focus(items, Focus("module", 0), -1) == Focus("module", 0)
    assert step_focus(items, Focus("module", 5), +1) == Focus("module", 5)


def test_right_expands_then_enters() -> None:
    f, e = press_right(Focus("module", 2), frozenset())
    assert f == Focus("module", 2) and e == frozenset({2})
    f, e = press_right(f, e)
    assert f == Focus("lesson", 11) and e == frozenset({2})
    assert press_right(Focus("lesson", 11), e) == (Focus("lesson", 11), e)


def test_left_goes_to_module_then_collapses() -> None:
    e = frozenset({2, 4})
    f, e2 = press_left(Focus("lesson", 12), e)
    assert f == Focus("module", 2) and e2 == e
    f, e3 = press_left(f, e2)
    assert f == Focus("module", 2) and e3 == frozenset({4})
    assert press_left(f, e3) == (f, e3)


def test_visible_focus_moves_hidden_lesson_to_header() -> None:
    assert visible_focus(Focus("lesson", 12), frozenset()) == Focus("module", 2)
    assert visible_focus(Focus("lesson", 12), frozenset({2})) == Focus("lesson", 12)
    assert visible_focus(Focus("module", 3), frozenset()) == Focus("module", 3)


def test_scroll_helpers() -> None:
    assert scroll_to_show(top=700, height=40, scroll=0) == 108
    assert scroll_to_show(top=50, height=40, scroll=100) == 50
    assert scroll_to_show(top=200, height=40, scroll=100) == 100
    assert centred_scroll(top=1524, height=40, total=1564) == 1564 - TREE_H
    assert centred_scroll(top=0, height=54, total=400) == 0


def test_item_at_uses_scroll_and_rejects_outside() -> None:
    items = tree_items(ALL_MODULES)
    row = item_for(items, Focus("lesson", 20))
    assert row is not None
    assert item_at(items, 600, screen_rect(row, 600).center) == row
    assert item_at(items, 0, (-1, -1)) is None and item_at(items, 0, (500, 300)) is None
    assert item_at(items, 0, (100, 80)) is None  # the strip is not part of the tree
    assert item_at(tree_items(frozenset()), 0, (100, 720)) is None  # below the last header


def test_clamp_row() -> None:
    assert clamp_row(99) == 30 and clamp_row(-3) == 0 and clamp_row(None) == 0
    assert clamp_row(True) == 0 and clamp_row("4") == 0 and clamp_row(12) == 12
