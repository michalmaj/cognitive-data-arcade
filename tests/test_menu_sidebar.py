"""Main-menu sidebar as a folder tree: independent modules, keys, strip, scrolling."""

from __future__ import annotations

from pathlib import Path

import pygame
import pytest

import cognitive_data_arcade.ui.menu as menu_mod
from cognitive_data_arcade.data.lesson_catalogue import LESSONS, MODULES
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.i18n import PL
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.act_intro_scene import ActIntroScene
from cognitive_data_arcade.ui.menu import LessonMenuScene
from cognitive_data_arcade.ui.menu_model import (
    ALL_MODULES,
    SIDEBAR_BOTTOM,
    TREE_TOP,
    Focus,
    TreeItem,
    item_for,
)


@pytest.fixture(autouse=True)
def _font():
    pygame.font.init()
    yield


def _pm(tmp_path: Path) -> ProfileManager:
    return ProfileManager(tmp_path / "p.json")


def _key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="")


def _click(pos: tuple[int, int]) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1)


def _move(pos: tuple[int, int]) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEMOTION, pos=pos, buttons=(0, 0, 0))


def _item(scene: LessonMenuScene, kind: str, index: int) -> TreeItem:
    return next(i for i in scene._items if i.kind == kind and i.index == index)


def test_header_click_toggles_only_that_module(tmp_path: Path) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 0)  # module 0 expanded by default
    s.handle_event(_click(s._item_rect(_item(s, "module", 3)).center))
    assert s._expanded == frozenset({0, 3}) and s._focus == Focus("module", 3)
    s.handle_event(_click(s._item_rect(_item(s, "module", 3)).center))
    assert s._expanded == frozenset({0})


def test_keys_follow_folder_tree(tmp_path: Path) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 2)
    s.handle_event(_key(pygame.K_LEFT))
    assert s._focus == Focus("module", 0)
    s.handle_event(_key(pygame.K_LEFT))
    assert s._expanded == frozenset()
    s.handle_event(_key(pygame.K_DOWN))
    assert s._focus == Focus("module", 1)
    s.handle_event(_key(pygame.K_RIGHT))
    assert s._expanded == frozenset({1})
    s.handle_event(_key(pygame.K_RIGHT))
    assert s._focus == Focus("lesson", 5) and s._selected == 5


def test_plus_minus_and_strip_buttons(tmp_path: Path) -> None:
    pm = _pm(tmp_path)
    s = LessonMenuScene(pm, PL, 0)
    s.handle_event(_key(pygame.K_EQUALS))
    assert s._expanded == ALL_MODULES
    s.handle_event(_key(pygame.K_KP_MINUS))
    assert s._expanded == frozenset()
    assert s._focus == Focus("module", 0) and pm.load().menu_expanded_modules == []
    s.handle_event(_click(s._strip_rects["expand_all"].center))
    assert s._expanded == ALL_MODULES
    s.handle_event(_click(s._strip_rects["collapse_all"].center))
    assert s._expanded == frozenset()
    s.handle_event(_key(pygame.K_KP_PLUS))
    assert s._expanded == ALL_MODULES
    s.handle_event(_key(pygame.K_MINUS))
    assert s._expanded == frozenset()


def test_collapse_with_focus_inside_moves_to_header(tmp_path: Path) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 7)
    s.handle_event(_click(s._item_rect(_item(s, "module", 1)).center))
    assert s._focus == Focus("module", 1) and 1 not in s._expanded
    s.handle_event(_key(pygame.K_t))
    assert not s.is_done()
    s.handle_event(_key(pygame.K_RETURN))
    assert s.is_done() and isinstance(s.next_scene(), ActIntroScene)


def test_focus_stays_visible_when_everything_expanded(tmp_path: Path) -> None:
    pm = _pm(tmp_path)
    pm.set_menu_expanded(range(6))
    s = LessonMenuScene(pm, PL, 30)

    def visible() -> bool:
        item = item_for(s._items, s._focus)
        assert item is not None
        r = s._item_rect(item)
        return r.top >= TREE_TOP and r.bottom <= SIDEBAR_BOTTOM

    assert visible()
    for _ in range(40):
        s.handle_event(_key(pygame.K_UP))
        assert visible()


def test_stale_expanded_values_open_safely(tmp_path: Path) -> None:
    for i, bad in enumerate(("abc", [9], [True], [1, 1], [-1], {"a": 1}, None)):
        pm = ProfileManager(tmp_path / f"p{i}.json")
        p = pm.load()
        p.menu_expanded_modules = bad  # type: ignore[assignment]
        pm.save(p)
        s = LessonMenuScene(pm, PL, 12)
        s.draw(pygame.Surface((1024, 768)))
        assert 2 in s._expanded and s._focus == Focus("lesson", 12)


def test_opening_on_collapsed_module_expands_and_saves(tmp_path: Path) -> None:
    pm = _pm(tmp_path)
    pm.set_menu_expanded([0])
    pm.set_last_lesson(32)
    s = LessonMenuScene(pm, PL)
    assert s._focus == Focus("lesson", 29) and s._expanded == frozenset({0, 5})
    assert pm.load().menu_expanded_modules == [0, 5]


def test_default_expansion_is_not_saved(tmp_path: Path) -> None:
    pm = _pm(tmp_path)
    s = LessonMenuScene(pm, PL, 12)
    assert s._expanded == frozenset({2}) and pm.load().menu_expanded_modules is None


def test_clicks_on_empty_space_change_nothing(tmp_path: Path) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 1)
    before = (s._focus, s._expanded)
    gap_x = s._strip_rects["collapse_all"].right + 20
    for pos in [(gap_x, 82), (100, 725), (-1, -1), (339, 99), (1030, 300), (500, 770)]:
        s.handle_event(_click(pos))
    assert (s._focus, s._expanded) == before and not s.is_done()


def test_disabled_strip_button_is_ignored(tmp_path: Path) -> None:
    pm = _pm(tmp_path)
    pm.set_menu_expanded(range(6))
    s = LessonMenuScene(pm, PL, 3)
    before = (s._focus, s._expanded, s._scrollbar.scroll)
    s.handle_event(_click(s._strip_rects["expand_all"].center))
    assert (s._focus, s._expanded, s._scrollbar.scroll) == before


def test_language_toggle_rebuilds_strip(tmp_path: Path) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 0)
    pl_rect = s._strip_rects["collapse_all"].copy()
    s.handle_event(_key(pygame.K_l))
    assert s._strip_rects["collapse_all"] != pl_rect
    s.handle_event(_click(s._strip_rects["collapse_all"].center))
    assert s._expanded == frozenset()


def test_wheel_scrolls_only_when_tree_overflows(tmp_path: Path) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 0)
    s.handle_event(pygame.event.Event(pygame.MOUSEWHEEL, y=-3, x=0))
    assert s._scrollbar.scroll == 0
    s.handle_event(_key(pygame.K_EQUALS))
    s.handle_event(pygame.event.Event(pygame.MOUSEWHEEL, y=-3, x=0))
    assert s._scrollbar.scroll > 0


def test_scrolled_click_hits_the_row_under_the_mouse(tmp_path: Path) -> None:
    pm = _pm(tmp_path)
    pm.set_menu_expanded(range(6))
    s = LessonMenuScene(pm, PL, 30)
    assert s._scrollbar.scroll > 0
    target = _item(s, "lesson", 27)
    s.handle_event(_click(s._item_rect(target).center))
    assert s._focus == Focus("lesson", 27) and s._selected == 27


def test_hover_follows_mouse_and_survives_relayout(tmp_path: Path) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 0)
    header_1 = _item(s, "module", 1)
    s.handle_event(_move(s._item_rect(header_1).center))
    assert s._hovered == header_1
    s.handle_event(_key(pygame.K_LEFT))  # focus module 0
    s.handle_event(_key(pygame.K_LEFT))  # collapse it: the headers below move up
    assert s._hovered == _item(s, "module", 5)
    s.handle_event(_move((600, 300)))
    assert s._hovered is None
    s.handle_event(_move(s._strip_rects["expand_all"].center))
    assert s._hovered_strip == "expand_all"


def test_out_of_range_selected_is_clamped(tmp_path: Path) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 99)
    assert s._selected == 30 and s._focus == Focus("lesson", 30)


def test_sidebar_text_fits() -> None:
    f15, f15m = get_font_px(15), get_font_px(15, "medium")
    assert all(92 + f15.size(lesson.name)[0] <= 316 - 10 for lesson in LESSONS)
    assert all(
        18 + 26 + 12 + f15m.size(m.name(lang))[0] <= 316 - 12
        for m in MODULES
        for lang in ("pl", "en")
    )


def test_missing_badge_icon_falls_back_to_circle(tmp_path: Path, monkeypatch) -> None:
    pm = _pm(tmp_path)
    for lesson in MODULES[0].lessons:
        pm.complete_lesson(lesson.num)
    monkeypatch.setattr(menu_mod, "load_badge_icon", lambda *a, **k: None)
    LessonMenuScene(pm, PL, 0).draw(pygame.Surface((1024, 768)))  # must not raise


def test_every_header_caption_counts_completed(tmp_path: Path) -> None:
    pm = _pm(tmp_path)
    pm.complete_lesson(1)
    s = LessonMenuScene(pm, PL, 10)  # module 1 expanded, module 0 collapsed
    assert s._module_caption(0) == "1 / 5 ukończone"
    assert s._module_caption(1) == "0 / 6 ukończone"


@pytest.mark.parametrize(
    "key", [pygame.K_EQUALS, pygame.K_KP_PLUS, pygame.K_RIGHT, pygame.K_LEFT, pygame.K_UP]
)
def test_any_tree_key_brings_a_scrolled_away_focus_back(tmp_path: Path, key: int) -> None:
    pm = _pm(tmp_path)
    pm.set_menu_expanded(range(6))
    s = LessonMenuScene(pm, PL, 30)
    for _ in range(30):
        s.handle_event(pygame.event.Event(pygame.MOUSEWHEEL, y=1, x=0))
    assert s._scrollbar.scroll == 0  # row 30 is off-screen now
    s.handle_event(_key(key))
    item = item_for(s._items, s._focus)
    assert item is not None
    r = s._item_rect(item)
    assert r.top >= TREE_TOP and r.bottom <= SIDEBAR_BOTTOM


def test_collapse_all_when_nothing_is_open_brings_focus_back(tmp_path: Path) -> None:
    pm = _pm(tmp_path)
    pm.set_menu_expanded([])
    s = LessonMenuScene(pm, PL, 0)
    s.handle_event(_key(pygame.K_MINUS))  # focus on header 0, everything collapsed
    s.handle_event(_key(pygame.K_MINUS))  # changes nothing, must not raise
    assert s._focus == Focus("module", 0) and s._expanded == frozenset()


@pytest.mark.parametrize("key", [pygame.K_s, pygame.K_p, pygame.K_o])
def test_menu_rebuilt_from_a_header_keeps_it_focused_and_collapsed(
    tmp_path: Path, key: int
) -> None:
    pm = _pm(tmp_path)
    s = LessonMenuScene(pm, PL, 2)
    s.handle_event(_key(pygame.K_LEFT))  # focus header 0
    s.handle_event(_key(pygame.K_LEFT))  # collapse module 0
    s.handle_event(_key(pygame.K_DOWN))
    s.handle_event(_key(pygame.K_DOWN))  # focus header 2
    s.handle_event(_key(key))
    nxt = s.next_scene()
    assert nxt is not None
    back = nxt._back  # type: ignore[attr-defined]
    assert isinstance(back, LessonMenuScene)
    assert back._focus == Focus("module", 2) and back._selected == 2
    assert back._expanded == frozenset() and pm.load().menu_expanded_modules == []


def test_header_focus_with_nothing_saved_keeps_the_default_view(tmp_path: Path) -> None:
    pm = _pm(tmp_path)
    s = LessonMenuScene(pm, PL, 12, focus_module=4)
    assert s._focus == Focus("module", 4) and s._expanded == frozenset({2})
    assert pm.load().menu_expanded_modules is None
    item = item_for(s._items, s._focus)
    assert item is not None
    r = s._item_rect(item)
    assert r.top >= TREE_TOP and r.bottom <= SIDEBAR_BOTTOM


def test_invalid_focus_module_falls_back_to_the_lesson(tmp_path: Path) -> None:
    for bad in (9, -1, True):
        s = LessonMenuScene(_pm(tmp_path), PL, 12, focus_module=bad)
        assert s._focus == Focus("lesson", 12) and 2 in s._expanded
