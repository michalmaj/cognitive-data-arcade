"""Scenes hit-test in canvas coordinates even when the window is larger (fullscreen)."""

from __future__ import annotations

from pathlib import Path

import pygame
import pytest

from cognitive_data_arcade.engine.i18n import PL
from cognitive_data_arcade.engine.pause import GameInfo, PausableGame
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.lesson_reader import LessonReaderScene
from cognitive_data_arcade.ui.profile_screen import ProfileScene


class _Stub(Scene):
    def handle_event(self, event: pygame.event.Event) -> None:
        pass

    def update(self, dt_ms: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        pass

    def is_done(self) -> bool:
        return False


@pytest.fixture
def fullscreen_window(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pretend the window is a 1920x1080 fullscreen surface."""
    pygame.init()
    big = pygame.Surface((1920, 1080))
    monkeypatch.setattr(pygame.display, "get_surface", lambda: big)


def _click(pos: tuple[int, int]) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1)


def test_reader_right_half_click_advances_when_fullscreen(fullscreen_window: None) -> None:
    reader = LessonReaderScene(3, PL, _Stub())
    reader.handle_event(_click((600, 400)))
    assert reader._idx == 1


def test_pause_hover_uses_canvas_coordinates(fullscreen_window: None, tmp_path: Path) -> None:
    pm = ProfileManager(tmp_path / "profile.json")
    info = GameInfo(title="T", description_lines=["d"], key_bindings=[("ESC", "pauza")])
    game = PausableGame(_Stub(), info, _Stub, PL, pm)
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    # Second pause item, centred on the 1024x768 canvas: panel y 226, items from y 298, step 40.
    game.handle_event(
        pygame.event.Event(pygame.MOUSEMOTION, pos=(512, 352), rel=(0, 0), buttons=(0, 0, 0))
    )
    assert game._selected == 1


def test_profile_footer_click_uses_canvas_height(fullscreen_window: None, tmp_path: Path) -> None:
    pm = ProfileManager(tmp_path / "profile.json")
    scene = ProfileScene(pm, PL, _Stub())
    # Alias edit field: Rect(220, footer_y + 15, 200, 24) with footer_y = 768 - 50.
    scene.handle_event(_click((320, 768 - 50 + 20)))
    assert scene._editing_alias is True
