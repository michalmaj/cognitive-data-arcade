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
    from cognitive_data_arcade.games.correlation_trap.scene import CorrelationTrapScene

    scene = CorrelationTrapScene(pm, PL)
    assert scene is not None


def test_scene_is_not_done_initially(pm):
    from cognitive_data_arcade.games.correlation_trap.scene import CorrelationTrapScene

    scene = CorrelationTrapScene(pm, PL)
    assert not scene.is_done()


def test_right_arrow_advances_phase(pm):
    from cognitive_data_arcade.games.correlation_trap.scene import CorrelationTrapScene

    scene = CorrelationTrapScene(pm, PL)
    assert scene.current_phase() == 1
    ev = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_RIGHT, "mod": 0, "unicode": ""})
    scene.handle_event(ev)
    assert scene.current_phase() == 2


def test_left_arrow_wraps_to_phase_3(pm):
    from cognitive_data_arcade.games.correlation_trap.scene import CorrelationTrapScene

    scene = CorrelationTrapScene(pm, PL)
    ev = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_LEFT, "mod": 0, "unicode": ""})
    scene.handle_event(ev)
    assert scene.current_phase() == 3


def test_draw_no_crash_all_phases(pm):
    from cognitive_data_arcade.games.correlation_trap.scene import CorrelationTrapScene

    surf = pygame.display.get_surface()
    scene = CorrelationTrapScene(pm, PL)
    for _ in range(3):
        scene.draw(surf)
        ev = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_RIGHT, "mod": 0, "unicode": ""})
        scene.handle_event(ev)


def test_right_arrow_wraps_from_phase_3_to_1(pm):
    from cognitive_data_arcade.games.correlation_trap.scene import CorrelationTrapScene

    scene = CorrelationTrapScene(pm, PL)
    # advance to phase 3
    ev_right = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_RIGHT, "mod": 0, "unicode": ""})
    scene.handle_event(ev_right)  # 1 -> 2
    scene.handle_event(ev_right)  # 2 -> 3
    assert scene.current_phase() == 3
    scene.handle_event(ev_right)  # 3 -> 1 (wrap)
    assert scene.current_phase() == 1


def test_mouse_event_offset():
    from cognitive_data_arcade.games.correlation_trap.scene import _offset_mouse_event

    ev = pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": (100, 200), "button": 1})
    adjusted = _offset_mouse_event(ev, dy=-48)
    assert adjusted.pos == (100, 152)  # y reduced by 48


def _traced(scene):
    from tools.gallery import CANVAS_SIZE, TracingCanvas

    canvas = TracingCanvas(CANVAS_SIZE)
    scene.draw(canvas)
    return canvas


def _right(scene, times=1):
    for _ in range(times):
        scene.handle_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT, mod=0, unicode="")
        )


@pytest.mark.parametrize("end", ["max", "min"])
def test_slider_values_at_extremes_stay_in_the_panel(pm, end):
    from cognitive_data_arcade.games.correlation_trap import phase_a
    from cognitive_data_arcade.games.correlation_trap.scene import CorrelationTrapScene
    from cognitive_data_arcade.ui.phase_bar import BAR_H
    from tools.gallery import _patched

    panel = pygame.Rect(0, BAR_H, phase_a._LEFT_W, 768 - BAR_H)
    with _patched():
        scene = CorrelationTrapScene(pm, PL)
        phase = scene._phases[0]
        for sl in phase._sliders:
            sl._value = sl._max if end == "max" else sl._min
        phase._regenerate()
        canvas = _traced(scene)
    values = {sl.value_text() for sl in phase._sliders}
    drawn = [b for b in canvas.blits if b.text in values and b.rect[1] < BAR_H + 260]
    assert len(drawn) >= len(phase._sliders)
    for b in drawn:
        assert panel.contains(pygame.Rect(b.rect)), (b.text, b.rect)
    assert phase_a._CHART_X >= phase_a._LEFT_W


def test_slider_drag_lands_under_the_pointer(pm):
    from cognitive_data_arcade.games.correlation_trap.scene import CorrelationTrapScene
    from cognitive_data_arcade.ui.phase_bar import BAR_H

    scene = CorrelationTrapScene(pm, PL)
    slider = scene._phases[0]._sliders[0]
    end = (slider._x + slider._w, slider._track_y() + BAR_H)
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=end))
    assert slider.value == slider._max


def test_strength_scale_marks_only_the_current_cell(pm):
    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.games.correlation_trap import phase_a
    from cognitive_data_arcade.games.correlation_trap.scene import CorrelationTrapScene
    from cognitive_data_arcade.ui.phase_bar import BAR_H

    scene = CorrelationTrapScene(pm, PL)
    assert abs(scene._phases[0]._result.r - 0.561) < 0.001
    surf = pygame.Surface((1024, 768))
    scene.draw(surf)
    fills = []
    for rect in phase_a._scale_rects():
        fills.append(tuple(surf.get_at((rect.left + 4, rect.top + BAR_H + 4)))[:3])
    assert fills == [colors.SURFACE_2] * 4 + [colors.ACCENT_BG]


def test_detection_hint_does_not_overlap_the_buttons(pm):
    from cognitive_data_arcade.games.correlation_trap.scene import CorrelationTrapScene
    from cognitive_data_arcade.ui.phase_bar import BAR_H
    from tools.gallery import _patched

    with _patched():
        scene = CorrelationTrapScene(pm, PL)
        _right(scene)
        canvas = _traced(scene)
    phase = scene._phases[1]
    hints = [b for b in canvas.blits if "potem" in b.text]
    assert hints
    for b in hints:
        for rect in phase._btn_rects[:2]:
            assert not pygame.Rect(b.rect).colliderect(rect.move(0, BAR_H)), (b.text, rect)


def test_answer_shows_a_mark(pm):
    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.games.correlation_trap.scene import CorrelationTrapScene
    from cognitive_data_arcade.ui.phase_bar import BAR_H

    scene = CorrelationTrapScene(pm, PL)
    _right(scene)
    phase = scene._phases[1]
    phase._answer(True)
    surf = pygame.Surface((1024, 768))
    scene.draw(surf)
    r = phase._mark_rect.move(0, BAR_H)
    pixels = {
        tuple(surf.get_at((x, y)))[:3]
        for x in range(r.left, r.right)
        for y in range(r.top, r.bottom)
    }
    expected = colors.DONE if phase._scenario().is_causal else colors.ERROR
    assert expected in pixels


@pytest.mark.parametrize(
    "r", [-0.9, -0.6, -0.45, -0.3, -0.2, -0.05, 0.0, 0.05, 0.2, 0.29, 0.31, 0.45, 0.6, 0.9]
)
def test_strength_scale_agrees_with_the_strength_row(r):
    from cognitive_data_arcade.games.correlation_trap.phase_a import _scale_index
    from cognitive_data_arcade.games.correlation_trap.simulator import strength_label

    label = strength_label(r)
    if label == "brak" or label.startswith("słaba"):
        expected = 2
    elif label.startswith("umiarkowana"):
        expected = 3 if r >= 0 else 1
    else:  # silna, bardzo silna
        expected = 4 if r >= 0 else 0
    assert _scale_index(r) == expected, (r, label)
