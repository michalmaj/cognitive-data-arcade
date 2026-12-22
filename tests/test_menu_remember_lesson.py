"""The main menu opens on the lesson the student last launched."""

from __future__ import annotations

from pathlib import Path

import pygame
import pytest

from cognitive_data_arcade.engine.i18n import PL
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.menu import _LESSON_DATA, LessonMenuScene


@pytest.fixture(autouse=True)
def _font():
    pygame.font.init()
    yield


def _pm(tmp_path: Path) -> ProfileManager:
    return ProfileManager(tmp_path / "profile.json")


def _row_of(num: int) -> int:
    return next(i for i, d in enumerate(_LESSON_DATA) if d["num"] == num)


def test_menu_opens_on_stored_lesson(tmp_path: Path) -> None:
    pm = _pm(tmp_path)
    pm.set_last_lesson(17)
    assert LessonMenuScene(pm, PL)._selected == _row_of(17)


@pytest.mark.parametrize("stored", [None, 5, 99, "abc"])
def test_menu_falls_back_to_first_row(tmp_path: Path, stored: object) -> None:
    pm = _pm(tmp_path)
    profile = pm.load()
    profile.last_lesson_num = stored  # type: ignore[assignment]
    pm.save(profile)
    assert LessonMenuScene(pm, PL)._selected == 0


def test_explicit_selected_wins(tmp_path: Path) -> None:
    pm = _pm(tmp_path)
    pm.set_last_lesson(17)
    assert LessonMenuScene(pm, PL, 2)._selected == 2


def test_last_row_is_scrolled_into_view(tmp_path: Path) -> None:
    pm = _pm(tmp_path)
    pm.set_last_lesson(_LESSON_DATA[-1]["num"])
    scene = LessonMenuScene(pm, PL)
    assert scene._selected == len(_LESSON_DATA) - 1
    assert scene._scrollbar.scroll > 0


def test_pause_menu_exit_returns_to_launched_lesson(tmp_path: Path) -> None:
    from unittest.mock import MagicMock

    from cognitive_data_arcade.engine.pause import GameInfo, PausableGame
    from cognitive_data_arcade.ui.game_launcher import game_factory_for_with_back

    pm = _pm(tmp_path)
    game_factory_for_with_back(4, pm, PL, back_scene=MagicMock())
    pausable = PausableGame(MagicMock(), GameInfo("t", [], []), MagicMock(), PL, pm)
    pausable._selected = 4  # pause menu item "Menu"
    pausable._activate()
    menu = pausable.next_scene()
    assert isinstance(menu, LessonMenuScene)
    assert menu._selected == _row_of(4)
