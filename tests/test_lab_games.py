"""Behaviour shared by module 3's lab games: the phase bar, finishing and slider drags.

Parametrised over the games that have moved onto the shared phase bar so far.
"""

from __future__ import annotations

import importlib
from pathlib import Path
from typing import Any

import pygame
import pytest

from cognitive_data_arcade.engine.i18n import PL
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.phase_bar import bar_layout

# (module path, class name, game title, phase names)
_GAMES: list[tuple[str, str, str, tuple[str, ...]]] = [
    (
        "cognitive_data_arcade.games.distribution_playground.scene",
        "DistributionPlaygroundScene",
        "Distribution Playground",
        ("Eksploracja", "Zgadywanie", "Porównanie"),
    ),
    (
        "cognitive_data_arcade.games.correlation_trap.scene",
        "CorrelationTrapScene",
        "Correlation Trap",
        ("Eksploracja", "Detekcja", "Sandbox"),
    ),
    (
        "cognitive_data_arcade.games.hypothesis_arena.scene",
        "HypothesisArenaScene",
        "Hypothesis Arena",
        ("Eksploracja", "Eksperyment", "Sandbox"),
    ),
    (
        "cognitive_data_arcade.games.prediction_slider.scene",
        "PredictionSliderScene",
        "Prediction Slider",
        ("Eksploracja", "Gra", "Sandbox"),
    ),
]
_IDS = [g[2] for g in _GAMES]


@pytest.fixture(autouse=True)
def _pg():
    pygame.init()
    pygame.display.set_mode((1024, 768))
    yield


def _make(game: tuple[str, str, str, tuple[str, ...]], tmp_path: Path) -> Any:
    cls = getattr(importlib.import_module(game[0]), game[1])
    pm = ProfileManager(tmp_path / "profile.json")
    pm.load()
    return cls(pm, PL)


def _phase_index(scene: Any) -> int:
    if hasattr(scene, "current_phase"):
        return int(scene.current_phase()) - 1
    return int(scene._phase_idx)


def _phase(scene: Any) -> Any:
    return scene._phases[_phase_index(scene)]


def _click(pos: tuple[int, int], button: int = 1) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=button, pos=pos)


def _key(key: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="")


@pytest.mark.parametrize("game", _GAMES, ids=_IDS)
def test_tab_click_opens_that_phase(game, tmp_path: Path) -> None:
    scene = _make(game, tmp_path)
    tabs = bar_layout(game[3]).tabs
    scene.handle_event(_click(tabs[2].center))
    assert _phase_index(scene) == 2
    assert scene._phase_switches == 1
    scene.handle_event(_click(tabs[2].center))
    assert _phase_index(scene) == 2
    assert scene._phase_switches == 1
    assert len(scene._phases_visited) == 2


@pytest.mark.parametrize("game", _GAMES, ids=_IDS)
def test_click_in_the_bar_does_not_reach_the_phase(game, tmp_path: Path) -> None:
    scene = _make(game, tmp_path)
    seen: list[pygame.event.Event] = []
    phase = _phase(scene)
    phase.handle_event = seen.append
    scene.handle_event(_click((5, 5)))
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(5, 5)))
    scene.handle_event(_click((5, 5), button=3))
    assert seen == []


@pytest.mark.parametrize("game", _GAMES, ids=_IDS)
def test_q_shows_the_summary_panel(game, tmp_path: Path) -> None:
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    scene = _make(game, tmp_path)
    scene.handle_event(_key(pygame.K_q))
    assert scene._show_summary
    assert not scene.is_done()
    scene.handle_event(_key(pygame.K_a))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), SessionSummaryScene)


@pytest.mark.parametrize("game", _GAMES, ids=_IDS)
def test_finish_click_shows_the_summary_panel(game, tmp_path: Path) -> None:
    scene = _make(game, tmp_path)
    scene.handle_event(_click(bar_layout(game[3]).finish.center))
    assert scene._show_summary
    assert not scene.is_done()


@pytest.mark.parametrize("game", _GAMES, ids=_IDS)
@pytest.mark.parametrize("what", ["arrow", "tab"])
def test_input_while_the_summary_shows_only_finishes(game, what: str, tmp_path: Path) -> None:
    scene = _make(game, tmp_path)
    scene.handle_event(_key(pygame.K_q))
    if what == "arrow":
        scene.handle_event(_key(pygame.K_RIGHT))
    else:
        scene.handle_event(_click(bar_layout(game[3]).tabs[1].center))
    assert _phase_index(scene) == 0
    assert scene._phase_switches == 0
    assert scene.is_done()


@pytest.mark.parametrize("game", _GAMES, ids=_IDS)
def test_summary_panel_names_the_game(game, tmp_path: Path) -> None:
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched

    with _patched():
        scene = _make(game, tmp_path)
        scene.handle_event(_key(pygame.K_q))
        canvas = TracingCanvas(CANVAS_SIZE)
        scene.draw(canvas)
    texts = {b.text for b in canvas.blits}
    assert f"{game[2]} — podsumowanie" in texts
    assert "Odwiedzone fazy: 1 / 3" in texts


@pytest.mark.parametrize("game", _GAMES, ids=_IDS)
def test_switching_phase_mid_drag_does_not_keep_dragging(game, tmp_path: Path) -> None:
    """A drag left behind in another phase must not move the slider on the next drag."""
    from cognitive_data_arcade.ui.phase_bar import BAR_H

    scene = _make(game, tmp_path)
    slider = _first_slider(_phase(scene))
    x, y = _track_point(slider)
    scene.handle_event(_click((x, y + BAR_H)))
    grabbed = slider.value
    scene.handle_event(_key(pygame.K_RIGHT))
    scene.handle_event(_key(pygame.K_LEFT))
    # A new press away from every control, then a drag far to the right.
    scene.handle_event(_click((1000, 700)))
    scene.handle_event(
        pygame.event.Event(pygame.MOUSEMOTION, pos=(1000, y + BAR_H), rel=(0, 0), buttons=(1, 0, 0))
    )
    assert slider.value == grabbed


def _first_slider(phase: Any) -> Any:
    for name in ("_sliders", "_sl_r", "_sl_n"):
        found = getattr(phase, name, None)
        if isinstance(found, list) and found:
            return found[0]
        if found is not None and not isinstance(found, list):
            return found
    raise AssertionError(f"no slider on {type(phase).__name__}")


def _track_point(slider: Any) -> tuple[int, int]:
    """A point on the slider's track, a quarter of the way along, in phase coordinates."""
    return slider._x + slider._w // 4, slider._track_y()
