# tests/test_module_complete_scene.py
from __future__ import annotations

from unittest.mock import MagicMock

import pygame
import pytest

from cognitive_data_arcade.engine.i18n import EN


@pytest.fixture(autouse=True)
def _init():
    pygame.font.init()
    yield


def _make_pm() -> MagicMock:
    pm = MagicMock()
    pm.load.return_value = MagicMock(
        completed_lessons=[1, 2, 3, 4, 6],
        arcade_points=150,
        science_points=50,
        language="pl",
    )
    return pm


def _key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="")


def test_escape_returns_to_menu():
    from cognitive_data_arcade.ui.menu import LessonMenuScene
    from cognitive_data_arcade.ui.module_complete_scene import ModuleCompleteScene

    scene = ModuleCompleteScene(0, _make_pm(), EN)
    scene.handle_event(_key(pygame.K_ESCAPE))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), LessonMenuScene)


def test_enter_goes_to_next_module():
    from cognitive_data_arcade.ui.act_intro_scene import ActIntroScene
    from cognitive_data_arcade.ui.module_complete_scene import ModuleCompleteScene

    scene = ModuleCompleteScene(0, _make_pm(), EN)
    scene.handle_event(_key(pygame.K_RETURN))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), ActIntroScene)


def test_last_module_enter_goes_to_menu():
    from cognitive_data_arcade.ui.menu import LessonMenuScene
    from cognitive_data_arcade.ui.module_complete_scene import ModuleCompleteScene

    scene = ModuleCompleteScene(5, _make_pm(), EN)  # module index 5 = last
    scene.handle_event(_key(pygame.K_RETURN))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), LessonMenuScene)


def test_clear_current_module_called_on_init():
    from cognitive_data_arcade.ui.module_complete_scene import ModuleCompleteScene

    pm = _make_pm()
    ModuleCompleteScene(0, pm, EN)
    pm.clear_current_module.assert_called_once()


def _click(pos: tuple[int, int]) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)


def _drawn(module_idx: int = 0):  # type: ignore[no-untyped-def]
    from cognitive_data_arcade.ui.module_complete_scene import ModuleCompleteScene

    scene = ModuleCompleteScene(module_idx, _make_pm(), EN)
    scene.draw(pygame.Surface((1024, 768)))
    return scene


def test_buttons_click_where_drawn():
    from cognitive_data_arcade.ui.menu import LessonMenuScene

    scene = _drawn()
    scene.handle_event(_click(scene._menu_btn_rect.center))
    assert isinstance(scene.next_scene(), LessonMenuScene)

    scene = _drawn()
    scene.handle_event(_click(scene._next_btn_rect.center))
    assert scene.is_done()


def test_buttons_are_drawn_where_they_click():
    # The menu button is drawn by draw_button: its rect matches button_size.
    from cognitive_data_arcade.ui.widgets import button_size

    scene = _drawn()
    assert scene._menu_btn_rect.size == button_size("Menu", "Esc")
    assert scene._next_btn_rect.size == button_size("Module 2", "Enter")


def test_click_while_the_home_prompt_is_open_only_closes_it():
    scene = _drawn()
    scene.handle_event(_click(scene._home_btn_rect.center))
    assert scene._show_home_prompt
    scene.handle_event(_click(scene._menu_btn_rect.center))
    assert not scene._show_home_prompt
    assert not scene.is_done()


@pytest.mark.parametrize("key", [pygame.K_RETURN, pygame.K_SPACE])
def test_enter_or_space_while_the_home_prompt_is_open_only_closes_it(key: int):
    scene = _drawn()
    scene.handle_event(_click(scene._home_btn_rect.center))
    scene.handle_event(_key(key))
    assert not scene._show_home_prompt
    assert not scene.is_done()
