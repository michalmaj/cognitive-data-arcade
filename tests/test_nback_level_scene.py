from __future__ import annotations

from pathlib import Path

import pygame

from cognitive_data_arcade.engine.i18n import PL
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.nback_level_scene import NBackLevelScene


def _make(tmp_path: Path) -> NBackLevelScene:
    pm = ProfileManager(tmp_path / "profile.json")
    return NBackLevelScene(pm, PL)


def _key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="")


def test_draws_without_crash(tmp_path: Path) -> None:
    pygame.init()
    surface = pygame.Surface((1024, 768))
    scene = _make(tmp_path)
    scene.draw(surface)


def test_initial_selection_is_zero(tmp_path: Path) -> None:
    scene = _make(tmp_path)
    assert scene._selected == 0


def test_up_down_navigate(tmp_path: Path) -> None:
    scene = _make(tmp_path)
    scene.handle_event(_key(pygame.K_DOWN))
    assert scene._selected == 1
    scene.handle_event(_key(pygame.K_UP))
    assert scene._selected == 0


def test_up_clamps_at_zero(tmp_path: Path) -> None:
    scene = _make(tmp_path)
    scene.handle_event(_key(pygame.K_UP))
    assert scene._selected == 0


def test_down_clamps_at_three(tmp_path: Path) -> None:
    scene = _make(tmp_path)
    for _ in range(20):
        scene.handle_event(_key(pygame.K_DOWN))
    assert scene._selected == 3


def test_enter_launches_how_to_play_scene(tmp_path: Path) -> None:
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    pygame.init()
    scene = _make(tmp_path)
    scene.handle_event(_key(pygame.K_RETURN))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), HowToPlayScene)


def test_esc_returns_to_lesson_menu(tmp_path: Path) -> None:
    from cognitive_data_arcade.ui.menu import LessonMenuScene

    scene = _make(tmp_path)
    scene.handle_event(_key(pygame.K_ESCAPE))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), LessonMenuScene)


def test_not_done_initially(tmp_path: Path) -> None:
    scene = _make(tmp_path)
    assert not scene.is_done()
    assert scene.next_scene() is None


def _click(pos) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)


def test_right_arrow_moves_selection(tmp_path: Path) -> None:
    scene = _make(tmp_path)
    scene.handle_event(_key(pygame.K_RIGHT))
    assert scene._selected == 1
    scene.handle_event(_key(pygame.K_LEFT))
    scene.handle_event(_key(pygame.K_LEFT))
    assert scene._selected == 0


def test_tile_click_selects_without_starting(tmp_path: Path) -> None:
    from cognitive_data_arcade.ui.level_picker import tile_rect
    from cognitive_data_arcade.ui.nback_level_scene import _ROW_Y

    pygame.init()
    scene = _make(tmp_path)
    scene.draw(pygame.Surface((1024, 768)))
    scene.handle_event(_click(tile_rect(3, _ROW_Y).center))
    assert scene._selected == 3 and not scene.is_done()


def test_play_button_click_starts_the_game(tmp_path: Path) -> None:
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene
    from cognitive_data_arcade.ui.level_picker import play_button_rect
    from cognitive_data_arcade.ui.nback_level_scene import _ROW_Y

    pygame.init()
    scene = _make(tmp_path)
    scene.draw(pygame.Surface((1024, 768)))
    scene.handle_event(_click(play_button_rect(_ROW_Y, PL.level_play).center))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), HowToPlayScene)


def test_play_skips_how_to_play_when_intros_are_off(tmp_path: Path) -> None:
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene
    from cognitive_data_arcade.ui.level_picker import play_button_rect
    from cognitive_data_arcade.ui.nback_level_scene import _ROW_Y

    pygame.init()
    pm = ProfileManager(tmp_path / "profile.json")
    pm.set_seen_intro(True)  # what the Options switch does
    scene = NBackLevelScene(pm, PL)
    scene.draw(pygame.Surface((1024, 768)))
    scene.handle_event(_click(play_button_rect(_ROW_Y, PL.level_play).center))
    assert scene.is_done()
    assert not isinstance(scene.next_scene(), HowToPlayScene)
