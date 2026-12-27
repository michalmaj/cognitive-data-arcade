# tests/test_distribution_scene.py
from __future__ import annotations

from pathlib import Path

import pygame
import pytest

from cognitive_data_arcade.engine.i18n import PL
from cognitive_data_arcade.profile.manager import ProfileManager


@pytest.fixture(autouse=True)
def pg():
    pygame.init()
    pygame.display.set_mode((1024, 720))
    yield
    pygame.quit()


@pytest.fixture()
def pm(tmp_path: Path) -> ProfileManager:
    p = ProfileManager(tmp_path / "profile.json")
    p.load()
    return p


def test_scene_init_no_crash(pm):
    from cognitive_data_arcade.games.distribution_playground.scene import (
        DistributionPlaygroundScene,
    )

    scene = DistributionPlaygroundScene(pm, PL)
    assert scene is not None


def test_scene_is_not_done_initially(pm):
    from cognitive_data_arcade.games.distribution_playground.scene import (
        DistributionPlaygroundScene,
    )

    scene = DistributionPlaygroundScene(pm, PL)
    assert not scene.is_done()


def test_right_arrow_advances_phase(pm):
    from cognitive_data_arcade.games.distribution_playground.scene import (
        DistributionPlaygroundScene,
    )

    scene = DistributionPlaygroundScene(pm, PL)
    assert scene.current_phase() == 1
    ev = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_RIGHT, "mod": 0, "unicode": ""})
    scene.handle_event(ev)
    assert scene.current_phase() == 2


def test_left_arrow_wraps_to_phase_3(pm):
    from cognitive_data_arcade.games.distribution_playground.scene import (
        DistributionPlaygroundScene,
    )

    scene = DistributionPlaygroundScene(pm, PL)
    ev = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_LEFT, "mod": 0, "unicode": ""})
    scene.handle_event(ev)
    assert scene.current_phase() == 3


def test_draw_no_crash_all_phases(pm):
    from cognitive_data_arcade.games.distribution_playground.scene import (
        DistributionPlaygroundScene,
    )

    surf = pygame.display.get_surface()
    assert surf is not None
    scene = DistributionPlaygroundScene(pm, PL)
    for _ in range(3):
        scene.draw(surf)
        ev = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_RIGHT, "mod": 0, "unicode": ""})
        scene.handle_event(ev)


def _all_phase_a_slider_sets(scene):
    """Phase A's sliders for each distribution shape, in turn."""
    phase = scene._phases[0]
    for shape in ("normal", "uniform", "exgaussian"):
        phase._tabs.select(shape)
        phase._build_sliders()
        yield phase


@pytest.mark.parametrize("end", ["max", "min"])
def test_slider_values_at_extremes_stay_in_the_panel(pm, end):
    from cognitive_data_arcade.games.distribution_playground import phase_a
    from cognitive_data_arcade.games.distribution_playground.scene import (
        DistributionPlaygroundScene,
    )
    from cognitive_data_arcade.ui.phase_bar import BAR_H
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched

    panel = pygame.Rect(0, BAR_H, phase_a._LEFT_W, 768 - BAR_H)
    with _patched():
        scene = DistributionPlaygroundScene(pm, PL)
        for phase in _all_phase_a_slider_sets(scene):
            for sl in phase._sliders:
                sl.set_value(sl._spec.max_val if end == "max" else sl._spec.min_val)
            phase._resimulate()
            canvas = TracingCanvas(CANVAS_SIZE)
            scene.draw(canvas)
            values = {sl.value_text() for sl in phase._sliders}
            drawn = [b for b in canvas.blits if b.text in values and b.rect[1] < BAR_H + 330]
            assert len(drawn) >= len(phase._sliders)
            for b in drawn:
                assert panel.contains(pygame.Rect(b.rect)), (b.text, b.rect)
    assert phase_a._CHART_X >= phase_a._LEFT_W


def test_slider_drag_lands_under_the_pointer(pm):
    from cognitive_data_arcade.games.distribution_playground.scene import (
        DistributionPlaygroundScene,
    )
    from cognitive_data_arcade.ui.phase_bar import BAR_H

    scene = DistributionPlaygroundScene(pm, PL)
    slider = scene._phases[0]._sliders[0]
    end = (slider._x + slider._w, slider._track_y() + BAR_H)
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=end))
    assert slider.value == slider._spec.max_val
