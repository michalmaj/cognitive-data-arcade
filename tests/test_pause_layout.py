"""Layout checks for the pause overlay drawn by PausableGame."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np
import pygame
import pytest

from cognitive_data_arcade.engine.i18n import EN, PL, Strings
from cognitive_data_arcade.engine.pause import _BORDER, GameInfo, PausableGame
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.profile.manager import ProfileManager

_MIN_GAP_PX = 8


class _Stub(Scene):
    def handle_event(self, event: pygame.event.Event) -> None:
        pass

    def update(self, dt_ms: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        pass

    def is_done(self) -> bool:
        return False


def _render(strings: Strings, tmp_path: Path, keyref: bool) -> np.ndarray:
    pygame.init()
    pm = ProfileManager(tmp_path / "profile.json")
    info = GameInfo(title="T", description_lines=["d"], key_bindings=[("Esc", "pauza")])
    game = PausableGame(_Stub(), info, _Stub, strings, pm)
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    if keyref:
        game._selected = 2
        game._activate()
    surface = pygame.Surface((1024, 768))
    game.draw(surface)
    return pygame.surfarray.array3d(surface)


def _ink_bottom(with_hint: np.ndarray, without_hint: np.ndarray) -> int:
    rows = np.where((with_hint != without_hint).any(axis=(0, 2)))[0]
    assert rows.size, "hint left no pixels"
    return int(rows.max())


def _bottom_border_row(pixels: np.ndarray) -> int:
    column = pixels[512]
    rows = np.where((column == np.array(_BORDER)).all(axis=1))[0]
    return int(rows.max())


@pytest.mark.parametrize("strings", [PL, EN], ids=["pl", "en"])
@pytest.mark.parametrize(
    ("keyref", "field"),
    [(False, "pause_hint_resume"), (True, "pause_hint_esc_back")],
    ids=["pause-menu", "keyref"],
)
def test_hint_clears_bottom_border(
    strings: Strings, keyref: bool, field: str, tmp_path: Path
) -> None:
    with_hint = _render(strings, tmp_path, keyref)
    blank = dataclasses.replace(strings, **{field: " "})
    without_hint = _render(blank, tmp_path, keyref)
    gap = _bottom_border_row(with_hint) - _ink_bottom(with_hint, without_hint)
    assert gap >= _MIN_GAP_PX
