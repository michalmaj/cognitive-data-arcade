"""Tests for ActIntroScene and make_act_intro factory."""

import re
from pathlib import Path

import pygame
import pytest

from cognitive_data_arcade.engine.i18n import EN, PL
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.act_intro_scene import ActIntroScene, make_act_intro


@pytest.fixture(autouse=True)
def _display():
    pygame.init()
    pygame.display.set_mode((1024, 768))
    yield
    pygame.quit()


def _pm(tmp_path: Path) -> ProfileManager:
    pm = ProfileManager(tmp_path / "p.json")
    pm.load()
    return pm


def test_act_intro_initial_not_done(tmp_path: Path) -> None:
    from unittest.mock import MagicMock

    from cognitive_data_arcade.engine.scene import Scene

    back = MagicMock(spec=Scene)
    scene = ActIntroScene(module_idx=0, pm=_pm(tmp_path), strings=PL, back_scene=back)
    assert not scene.is_done()


def test_act_intro_space_marks_done_and_seen(tmp_path: Path) -> None:
    from unittest.mock import MagicMock

    from cognitive_data_arcade.engine.scene import Scene

    pm = _pm(tmp_path)
    back = MagicMock(spec=Scene)
    scene = ActIntroScene(module_idx=2, pm=pm, strings=PL, back_scene=back)
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=" "))
    assert scene.is_done()
    assert 2 in pm.load().seen_act_intros


def test_act_intro_escape_exits_without_marking_seen(tmp_path: Path) -> None:
    from unittest.mock import MagicMock

    from cognitive_data_arcade.engine.scene import Scene

    pm = _pm(tmp_path)
    back = MagicMock(spec=Scene)
    scene = ActIntroScene(module_idx=1, pm=pm, strings=PL, back_scene=back)
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0, unicode=""))
    assert scene.is_done()
    assert 1 not in pm.load().seen_act_intros


def test_make_act_intro_returns_intro_scene_when_not_seen(tmp_path: Path) -> None:
    from unittest.mock import MagicMock

    from cognitive_data_arcade.engine.scene import Scene

    pm = _pm(tmp_path)
    back = MagicMock(spec=Scene)
    result = make_act_intro(pm, module_idx=0, strings=PL, back_scene=back)
    assert isinstance(result, ActIntroScene)


def test_make_act_intro_returns_back_when_already_seen(tmp_path: Path) -> None:
    from unittest.mock import MagicMock

    from cognitive_data_arcade.engine.scene import Scene

    pm = _pm(tmp_path)
    pm.set_seen_act_intro(0)
    back = MagicMock(spec=Scene)
    result = make_act_intro(pm, module_idx=0, strings=PL, back_scene=back)
    assert result is back


def test_draw_does_not_crash(tmp_path: Path) -> None:
    from unittest.mock import MagicMock

    from cognitive_data_arcade.engine.scene import Scene

    back = MagicMock(spec=Scene)
    scene = ActIntroScene(module_idx=3, pm=_pm(tmp_path), strings=EN, back_scene=back)
    surface = pygame.display.get_surface()
    scene.draw(surface)


def test_start_button_is_drawn(tmp_path: Path) -> None:
    from unittest.mock import MagicMock

    from cognitive_data_arcade.engine.scene import Scene

    back = MagicMock(spec=Scene)
    scene = ActIntroScene(module_idx=0, pm=_pm(tmp_path), strings=PL, back_scene=back)
    surface = pygame.Surface((1024, 768))
    scene.draw(surface)
    assert scene._start_rect is not None
    assert scene._start_rect.top >= 768 - 80
    assert scene._start_rect.bottom <= 768


def test_act_texts_have_no_spaced_hyphens() -> None:
    from cognitive_data_arcade.data.act_content import ACT_BRIDGES, ACT_INTROS
    from cognitive_data_arcade.data.home_prompts import HOME_PROMPTS

    texts = [
        value
        for entry in [*ACT_INTROS, *ACT_BRIDGES]
        for key, value in entry.items()
        if key.startswith(("title_", "text_"))
    ]
    texts += [value for prompt in HOME_PROMPTS.values() for value in prompt.values()]
    # A hyphen used as a dash: spaced, or ending a line ("…badania -\n").
    dash = re.compile(r" -(\s|$)")
    assert [t for t in texts if dash.search(t)] == []
