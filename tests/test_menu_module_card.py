"""Main-menu panel when a module header is focused: the module card."""

from __future__ import annotations

from pathlib import Path

import pygame
import pytest

from cognitive_data_arcade.engine.i18n import EN, PL, get_strings
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.act_intro_scene import ActIntroScene
from cognitive_data_arcade.ui.menu import LessonMenuScene
from cognitive_data_arcade.ui.menu_model import Focus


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


@pytest.mark.parametrize("module_idx", range(6))
@pytest.mark.parametrize("lang", ["pl", "en"])
def test_module_card_fits(tmp_path: Path, module_idx: int, lang: str) -> None:
    pm = _pm(tmp_path)
    p = pm.load()
    p.current_module_idx = 1
    pm.save(p)
    s = LessonMenuScene(pm, get_strings(lang), 0)
    s._focus = Focus("module", module_idx)
    s.draw(pygame.Surface((1024, 768)))
    r = s._panel_rects
    assert "theory" not in r and s._teoria_btn_rect is None
    assert all(x.left >= 388 and x.right <= 1024 - 48 and x.bottom <= 732 - 16 for x in r.values())
    order = ["banner", "eyebrow", "title", "tags", "desc", "play"]
    assert all(r[a].bottom <= r[b].top for a, b in zip(order, order[1:], strict=False))


def test_module_card_button_runs_module(tmp_path: Path) -> None:
    pm = _pm(tmp_path)
    s = LessonMenuScene(pm, PL, 0)
    s.handle_event(_key(pygame.K_LEFT))
    s.draw(pygame.Surface((1024, 768)))
    assert s._play_btn_rect is not None
    s.handle_event(_click(s._play_btn_rect.center))
    assert isinstance(s.next_scene(), ActIntroScene) and pm.load().current_module_idx == 0


def test_lesson_panel_returns_after_module_card(tmp_path: Path) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 0)
    s.handle_event(_key(pygame.K_LEFT))
    s.draw(pygame.Surface((1024, 768)))
    assert s._teoria_btn_rect is None
    s.handle_event(_key(pygame.K_DOWN))
    s.draw(pygame.Surface((1024, 768)))
    assert s._teoria_btn_rect is not None and "theory" in s._panel_rects


def test_polish_lesson_count_plural(tmp_path: Path) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 0)
    assert [s._lessons_label(n) for n in (4, 5, 6, 22, 12)] == [
        "4 lekcje",
        "5 lekcji",
        "6 lekcji",
        "22 lekcje",
        "12 lekcji",
    ]
    assert LessonMenuScene(_pm(tmp_path), EN, 0)._lessons_label(4) == "4 lessons"


def test_module_card_has_no_goals(tmp_path: Path) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 0)
    s._focus = Focus("module", 2)
    s.draw(pygame.Surface((1024, 768)))
    assert "goals" not in s._panel_rects
