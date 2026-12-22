"""Main-menu sidebar: modules as collapsible sections, ←/→ module jumps, clicks."""

from __future__ import annotations

from pathlib import Path

import pygame
import pytest

import cognitive_data_arcade.ui.menu as menu_mod
from cognitive_data_arcade.data.lesson_catalogue import LESSONS, MODULES, row_of
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.i18n import PL
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.act_intro_scene import ActIntroScene
from cognitive_data_arcade.ui.menu import LessonMenuScene
from cognitive_data_arcade.ui.menu_model import SidebarItem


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


def _item(scene: LessonMenuScene, kind: str, index: int) -> SidebarItem:
    return next(i for i in scene._layout if i.kind == kind and i.index == index)


def test_down_across_module_boundary_expands_next_module(tmp_path: Path) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 4)
    s.handle_event(_key(pygame.K_DOWN))
    assert s._selected == 5 and s.expanded_module == 1
    assert any(i.kind == "lesson" and i.index == 5 for i in s._layout)


def test_right_jumps_to_next_module_first_incomplete(tmp_path: Path) -> None:
    pm = _pm(tmp_path)
    pm.complete_lesson(7)
    s = LessonMenuScene(pm, PL, 0)
    s.handle_event(_key(pygame.K_RIGHT))
    assert s._selected == 6 and s.expanded_module == 1


def test_left_at_first_module_stays(tmp_path: Path) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 2)
    s.handle_event(_key(pygame.K_LEFT))
    assert s._selected == 2 and not s.is_done()


def test_click_other_header_expands_it(tmp_path: Path) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 0)
    s.handle_event(_click(_item(s, "header", 3).rect.center))
    assert s.expanded_module == 3 and s._selected == 15 and not s.is_done()


def test_click_expanded_header_changes_nothing(tmp_path: Path) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 2)
    s.handle_event(_click(_item(s, "header", 0).rect.center))
    assert s._selected == 2 and not s.is_done()


def test_click_lesson_row_selects_it(tmp_path: Path) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 0)
    s.handle_event(_click(_item(s, "lesson", 3).rect.center))
    assert s._selected == 3 and not s.is_done()


def test_run_module_button_opens_act_intro_then_runner(tmp_path: Path) -> None:
    pm = _pm(tmp_path)
    s = LessonMenuScene(pm, PL, 6)
    s.handle_event(_click(_item(s, "run_module", 1).rect.center))
    assert s.is_done() and isinstance(s.next_scene(), ActIntroScene)
    assert pm.load().current_module_idx == 1


def test_wheel_does_nothing(tmp_path: Path) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 3)
    s.handle_event(pygame.event.Event(pygame.MOUSEWHEEL, y=-3, x=0))
    assert s._selected == 3


def test_click_on_gap_changes_nothing(tmp_path: Path) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 1)
    run = _item(s, "run_module", 0).rect
    for pos in [(5, run.top - 3), (340, 300), (-1, -1), (200, 731)]:
        s.handle_event(_click(pos))
    assert s._selected == 1 and not s.is_done()


def test_hover_follows_mouse_and_survives_relayout(tmp_path: Path) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 0)
    header_5 = _item(s, "header", 5)
    s.handle_event(
        pygame.event.Event(pygame.MOUSEMOTION, pos=header_5.rect.center, buttons=(0, 0, 0))
    )
    assert s._hovered == header_5
    s.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(600, 300), buttons=(0, 0, 0)))
    assert s._hovered is None


def test_out_of_range_selected_is_clamped(tmp_path: Path) -> None:
    assert LessonMenuScene(_pm(tmp_path), PL, 99)._selected == 30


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


def test_menu_opens_on_last_lesson_and_expands_its_module(tmp_path: Path) -> None:
    pm = _pm(tmp_path)
    pm.set_last_lesson(32)
    s = LessonMenuScene(pm, PL)
    assert s._selected == row_of(32) == 29 and s.expanded_module == 5


def test_every_header_caption_counts_completed(tmp_path: Path) -> None:
    pm = _pm(tmp_path)
    pm.complete_lesson(1)
    s = LessonMenuScene(pm, PL, 10)  # module 2 expanded, module 1 collapsed
    assert s._module_caption(0) == "1 / 5 ukończone"
    assert s._module_caption(1) == "0 / 6 ukończone"
