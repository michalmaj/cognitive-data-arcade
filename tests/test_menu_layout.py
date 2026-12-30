"""Main-menu top bar, lesson panel and hint bar: nothing overlaps or leaves its area."""

from __future__ import annotations

from pathlib import Path

import pygame
import pytest

from cognitive_data_arcade.data.lesson_catalogue import LESSONS
from cognitive_data_arcade.engine.i18n import PL, get_strings
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.act_intro_scene import ActIntroScene
from cognitive_data_arcade.ui.menu import LessonMenuScene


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


def _no_overlap(rects: list[pygame.Rect]) -> bool:
    return all(not a.colliderect(b) for k, a in enumerate(rects) for b in rects[k + 1 :])


def _busy(tmp_path: Path, lang: str) -> LessonMenuScene:
    """Worst case for the top bar: everything completed, a huge streak, a module running."""
    pm = _pm(tmp_path)
    for lesson in LESSONS:
        pm.complete_lesson(lesson.num)
    p = pm.load()
    p.streak_days = 999
    p.current_module_idx = 5
    pm.save(p)
    s = LessonMenuScene(pm, get_strings(lang), 0)
    s.draw(pygame.Surface((1024, 768)))
    return s


@pytest.mark.parametrize("lang", ["pl", "en"])
def test_topbar_chips_do_not_overlap(tmp_path: Path, lang: str) -> None:
    r = _busy(tmp_path, lang)._topbar_rects
    assert set(r) == {"brand", "subtitle", "streak", "progress", "lang"}
    rects = list(r.values())
    assert _no_overlap(rects)
    assert all(x.left >= 0 and x.right <= 1024 - 24 and x.bottom <= 64 for x in rects)


def test_topbar_no_overlap_after_language_toggle(tmp_path: Path) -> None:
    s = _busy(tmp_path, "pl")
    s.handle_event(_key(pygame.K_l))
    s.draw(pygame.Surface((1024, 768)))
    assert _no_overlap(list(s._topbar_rects.values()))


def test_topbar_hides_streak_chip_without_streak(tmp_path: Path) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 0)
    s.draw(pygame.Surface((1024, 768)))
    assert "streak" not in s._topbar_rects


@pytest.mark.parametrize("lang", ["pl", "en"])
def test_hint_bar_fits(tmp_path: Path, lang: str) -> None:
    s = _busy(tmp_path, lang)
    assert len(s._hint_rects) == 9
    assert s._hint_rects[0].left >= 20 and s._hint_rects[-1].right <= 1024 - 20
    assert all(h.top >= 732 and h.bottom <= 768 for h in s._hint_rects)
    assert _no_overlap(s._hint_rects)


@pytest.mark.parametrize("row", range(31))
@pytest.mark.parametrize("lang", ["pl", "en"])
def test_panel_fits_for_every_lesson(tmp_path: Path, row: int, lang: str) -> None:
    pm = _pm(tmp_path)
    p = pm.load()
    p.current_module_idx = 1
    pm.save(p)
    s = LessonMenuScene(pm, get_strings(lang), row)
    s.draw(pygame.Surface((1024, 768)))
    r = s._panel_rects
    assert all(x.left >= 388 and x.right <= 1024 - 48 and x.bottom <= 732 - 16 for x in r.values())
    assert r["desc"].width <= 560
    order = ["banner", "eyebrow", "title", "tags", "desc", "play", "goals"]
    assert all(r[a].bottom <= r[b].top for a, b in zip(order, order[1:]))
    assert r["goals"].top >= r["play"].bottom + 24 and r["goals"].width <= 560


def test_banner_click_opens_act_intro(tmp_path: Path) -> None:
    pm = _pm(tmp_path)
    pm.set_current_module(2)
    s = LessonMenuScene(pm, PL, 0)
    s.draw(pygame.Surface((1024, 768)))
    assert s._banner_rect is not None
    s.handle_event(_click(s._banner_rect.center))
    assert isinstance(s.next_scene(), ActIntroScene)
    assert pm.load().current_module_idx == 2


@pytest.mark.parametrize("bad", [9, -1, "2", None])
def test_banner_hidden_for_bad_module_index(tmp_path: Path, bad: object) -> None:
    pm = _pm(tmp_path)
    p = pm.load()
    p.current_module_idx = bad  # type: ignore[assignment]
    pm.save(p)
    s = LessonMenuScene(pm, PL, 0)
    s.draw(pygame.Surface((1024, 768)))
    assert "banner" not in s._panel_rects and s._banner_rect is None


def test_theory_disabled_when_no_content(tmp_path: Path, monkeypatch) -> None:
    s = LessonMenuScene(_pm(tmp_path), PL, 0)
    monkeypatch.setattr(s, "_teoria_available", lambda: False)
    s.draw(pygame.Surface((1024, 768)))
    assert s._teoria_btn_rect is not None
    s.handle_event(_click(s._teoria_btn_rect.center))
    assert not s.is_done()


def test_panel_goals_follow_the_selected_lesson_and_language(tmp_path: Path, monkeypatch) -> None:
    from cognitive_data_arcade.engine.i18n import EN
    from cognitive_data_arcade.ui import menu

    seen: list[tuple[str, tuple[str, ...]]] = []
    real = menu.draw_goals

    def record(surface, pos, width, heading, goals):
        seen.append((heading, tuple(goals)))
        return real(surface, pos, width, heading, goals)

    monkeypatch.setattr(menu, "draw_goals", record)
    LessonMenuScene(_pm(tmp_path), PL, 0).draw(pygame.Surface((1024, 768)))
    assert seen[-1] == (PL.goals_heading, LESSONS[0].goals("pl"))
    LessonMenuScene(_pm(tmp_path), EN, 12).draw(pygame.Surface((1024, 768)))
    assert seen[-1] == (EN.goals_heading, LESSONS[12].goals("en"))
