from __future__ import annotations

import pygame
import pytest

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine import fonts as _fonts_module
from cognitive_data_arcade.engine.i18n import PL
from cognitive_data_arcade.games.cognitive_dashboard.mode_scene import (
    _ROW_Y,
    CognitiveDashboardModeScene,
    _tile_rect,
)
from cognitive_data_arcade.profile.manager import ProfileManager


@pytest.fixture(autouse=True)
def pg() -> None:
    pygame.init()
    _fonts_module._cache.clear()
    _fonts_module._found_name = None
    yield
    pygame.quit()


def _scene(tmp_path) -> CognitiveDashboardModeScene:
    return CognitiveDashboardModeScene(ProfileManager(tmp_path / "profile.json"), PL)


def _key(key: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="")


def _click(pos: tuple[int, int]) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)


def test_mode_tile_without_data_is_disabled(tmp_path) -> None:
    scene = _scene(tmp_path)
    tile = _tile_rect(0, _ROW_Y)
    scene.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=tile.center))
    surface = pygame.Surface((1024, 768))
    scene.draw(surface)
    assert tuple(surface.get_at((tile.x + 12, tile.y + 12)))[:3] == colors.SURFACE

    scene._selected = 0
    scene.handle_event(_key(pygame.K_RETURN))
    assert not scene.is_done()
    scene.handle_event(_click(tile.center))
    assert not scene.is_done()


def test_selection_skips_the_disabled_tile(tmp_path) -> None:
    scene = _scene(tmp_path)
    assert scene._selected == 1
    scene.handle_event(_key(pygame.K_LEFT))  # the picker wraps, as before; it skips tile 0
    assert scene._selected == 2
    scene.handle_event(_key(pygame.K_RIGHT))
    assert scene._selected == 1


def test_play_button_click_starts_the_dashboard(tmp_path) -> None:
    from cognitive_data_arcade.ui.level_picker import play_button_rect

    scene = _scene(tmp_path)
    scene.draw(pygame.Surface((1024, 768)))
    scene.handle_event(_click(play_button_rect(_ROW_Y, PL.level_play).center))
    assert scene.is_done()


def test_eyebrow_names_the_lesson(tmp_path) -> None:
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched

    with _patched():
        scene = _scene(tmp_path)
        canvas = TracingCanvas(CANVAS_SIZE)
        scene.draw(canvas)
    texts = {b.text for b in canvas.blits}
    assert "LEKCJA 11 · PORÓWNYWANIE ZADAŃ POZNAWCZYCH" in texts
    assert "Cognitive Dashboard" in texts


def test_tile_click_selects_without_starting(tmp_path) -> None:
    scene = _scene(tmp_path)
    scene.handle_event(_click(_tile_rect(2, _ROW_Y).center))
    assert scene._selected == 2
    assert not scene.is_done()
