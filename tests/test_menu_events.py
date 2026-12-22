from __future__ import annotations

from unittest.mock import MagicMock

import pygame
import pytest

from cognitive_data_arcade.engine.i18n import EN
from cognitive_data_arcade.ui.menu import LessonMenuScene


@pytest.fixture(autouse=True)
def _init():
    pygame.font.init()
    yield


def _make(selected=0):
    pm = MagicMock()
    pm.load.return_value = MagicMock(
        alias="T",
        device_uuid="x",
        music_enabled=True,
        sfx_enabled=True,
        music_volume=1.0,
        sfx_volume=1.0,
        seen_intro=False,
        streak_days=0,
    )
    return LessonMenuScene(pm, EN, selected)


def _key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="")


def test_esc_quits():
    s = _make()
    s.handle_event(_key(pygame.K_ESCAPE))
    assert s.is_done() and s.next_scene() is None


def test_down_increments_selected():
    s = _make(selected=0)
    s.handle_event(_key(pygame.K_DOWN))
    assert s._selected == 1


def test_up_clamps_at_zero():
    s = _make(selected=0)
    s.handle_event(_key(pygame.K_UP))
    assert s._selected == 0


def test_enter_on_lesson2_launches_rt_lab():
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    pygame.init()
    s = _make(selected=0)
    s.handle_event(_key(pygame.K_DOWN))  # idx 1 = lesson 2
    s.handle_event(_key(pygame.K_RETURN))
    assert s.is_done()
    assert isinstance(s.next_scene(), HowToPlayScene)


def test_enter_does_not_show_popup():
    s = _make(selected=0)
    assert not hasattr(s, "_popup_visible") or not s._popup_visible
    s.handle_event(_key(pygame.K_RETURN))
    # No popup attribute expected
    assert not getattr(s, "_popup_visible", False)


def test_sidebar_click_changes_selection():
    pygame.init()
    surface = pygame.Surface((1024, 768))
    s = _make(selected=0)
    s.draw(surface)  # populate _play_btn_rect
    row_2 = next(i for i in s._layout if i.kind == "lesson" and i.index == 2)
    click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=row_2.rect.center, button=1)
    s.handle_event(click)
    assert s._selected == 2


def test_down_at_last_row_stays():
    s = _make(selected=30)
    s.handle_event(_key(pygame.K_DOWN))
    assert s._selected == 30


def test_click_run_module_button_opens_runner():
    from cognitive_data_arcade.ui.act_intro_scene import ActIntroScene

    pygame.init()
    s = _make()
    run = next(i for i in s._layout if i.kind == "run_module" and i.index == 0)
    click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=run.rect.center)
    s.handle_event(click)
    assert s.is_done()
    assert isinstance(s.next_scene(), ActIntroScene)
