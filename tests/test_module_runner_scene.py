# tests/test_module_runner_scene.py
from __future__ import annotations

from unittest.mock import MagicMock

import pygame
import pytest

from cognitive_data_arcade.engine.i18n import EN
from cognitive_data_arcade.ui.module_runner_scene import ModuleRunnerScene


@pytest.fixture(autouse=True)
def _init():
    pygame.font.init()
    yield


def _make_pm(completed: list[int] | None = None) -> MagicMock:
    pm = MagicMock()
    pm.load.return_value = MagicMock(
        completed_lessons=completed or [],
        current_module_idx=None,
        language="pl",
    )
    return pm


def _key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="")


def test_find_current_step_none_complete():
    scene = ModuleRunnerScene(0, _make_pm(), EN)
    assert scene._current_step == 0


def test_find_current_step_first_two_complete():
    # Module 0 lesson nums: [1, 2, 3, 4, 6]
    scene = ModuleRunnerScene(0, _make_pm([1, 2]), EN)
    assert scene._current_step == 2  # third lesson (index 2)


def test_find_current_step_all_complete_stays_on_last():
    scene = ModuleRunnerScene(0, _make_pm([1, 2, 3, 4, 6]), EN)
    assert scene._current_step == 4  # last index


def test_keyboard_right_advances_step():
    scene = ModuleRunnerScene(0, _make_pm(), EN)
    scene.handle_event(_key(pygame.K_RIGHT))
    assert scene._current_step == 1


def test_keyboard_right_clamps_at_last():
    scene = ModuleRunnerScene(0, _make_pm(), EN)
    scene._current_step = 4
    scene.handle_event(_key(pygame.K_RIGHT))
    assert scene._current_step == 4


def test_keyboard_left_clamps_at_zero():
    scene = ModuleRunnerScene(0, _make_pm(), EN)
    scene.handle_event(_key(pygame.K_LEFT))
    assert scene._current_step == 0


def test_escape_sets_done_and_next_is_menu():
    from cognitive_data_arcade.ui.menu import LessonMenuScene

    scene = ModuleRunnerScene(0, _make_pm(), EN)
    scene.handle_event(_key(pygame.K_ESCAPE))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), LessonMenuScene)


def _click(pos: tuple[int, int]) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)


def _drawn(scene: ModuleRunnerScene) -> pygame.Surface:
    surface = pygame.Surface((1024, 768))
    scene.draw(surface)
    return surface


def test_menu_button_click_returns_to_the_menu():
    from cognitive_data_arcade.ui.menu import LessonMenuScene

    scene = ModuleRunnerScene(0, _make_pm(), EN)
    _drawn(scene)
    assert scene._menu_rect is not None
    scene.handle_event(_click(scene._menu_rect.center))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), LessonMenuScene)


def test_play_button_click_launches_the_lesson(monkeypatch):
    import cognitive_data_arcade.ui.game_launcher as launcher

    sentinel = MagicMock()
    monkeypatch.setattr(launcher, "game_factory_for_with_back", lambda *a, **k: sentinel)
    scene = ModuleRunnerScene(0, _make_pm(), EN)
    _drawn(scene)
    assert scene._zagraj_rect is not None
    scene.handle_event(_click(scene._zagraj_rect.center))
    assert scene.is_done()
    assert scene.next_scene() is sentinel


def test_hint_bar_sits_at_the_bottom():
    from cognitive_data_arcade.engine import colors

    surface = _drawn(ModuleRunnerScene(0, _make_pm(), EN))
    assert tuple(surface.get_at((5, 768 - 20)))[:3] == colors.SURFACE
