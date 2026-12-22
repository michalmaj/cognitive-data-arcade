"""Layout checks for the course syllabus screen."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pygame
import pytest

from cognitive_data_arcade.engine.i18n import EN, PL, Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.syllabus_scene import _BG, _H, _TOPBAR_H, _W, SyllabusScene

_FOOTER_TOP = _H - 32


class _Stub(Scene):
    def handle_event(self, event: pygame.event.Event) -> None:
        pass

    def update(self, dt_ms: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        pass

    def is_done(self) -> bool:
        return False


@pytest.mark.parametrize("strings", [PL, EN], ids=["pl", "en"])
def test_card_text_stays_inside_cards(strings: Strings, tmp_path: Path) -> None:
    pygame.init()
    scene = SyllabusScene(ProfileManager(tmp_path / "profile.json"), strings, _Stub())
    surface = pygame.Surface((_W, _H))
    scene.draw(surface)
    pixels = pygame.surfarray.array3d(surface)

    outside = np.ones((_W, _H), dtype=bool)
    for rect in scene._card_rects:
        outside[rect.left : rect.right, rect.top : rect.bottom] = False
    outside[:, : _TOPBAR_H + 1] = False
    outside[:, _FOOTER_TOP:] = False

    stray = np.argwhere(outside & (pixels != np.array(_BG)).any(axis=2))
    assert stray.size == 0, f"text outside cards at x,y {stray[:3].tolist()}"
