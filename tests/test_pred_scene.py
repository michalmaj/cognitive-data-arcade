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


def _right():
    return pygame.event.Event(
        pygame.KEYDOWN, {"key": pygame.K_RIGHT, "mod": 0, "unicode": "", "scancode": 0}
    )


def _left():
    return pygame.event.Event(
        pygame.KEYDOWN, {"key": pygame.K_LEFT, "mod": 0, "unicode": "", "scancode": 0}
    )


def test_initial_phase_idx(pm):
    from cognitive_data_arcade.games.prediction_slider.scene import PredictionSliderScene

    s = PredictionSliderScene(pm, PL)
    assert s._phase_idx == 0


def test_right_key_advances(pm):
    from cognitive_data_arcade.games.prediction_slider.scene import PredictionSliderScene

    s = PredictionSliderScene(pm, PL)
    s.handle_event(_right())
    assert s._phase_idx == 1
    s.handle_event(_right())
    assert s._phase_idx == 2
    s.handle_event(_right())
    assert s._phase_idx == 0


def test_left_key_wraps(pm):
    from cognitive_data_arcade.games.prediction_slider.scene import PredictionSliderScene

    s = PredictionSliderScene(pm, PL)
    s.handle_event(_left())
    assert s._phase_idx == 2


def test_is_done_false(pm):
    from cognitive_data_arcade.games.prediction_slider.scene import PredictionSliderScene

    s = PredictionSliderScene(pm, PL)
    assert s.is_done() is False


def test_next_scene_none(pm):
    from cognitive_data_arcade.games.prediction_slider.scene import PredictionSliderScene

    s = PredictionSliderScene(pm, PL)
    assert s.next_scene() is None


def test_mouse_event_offset(pm):
    from cognitive_data_arcade.games.prediction_slider.scene import PredictionSliderScene

    s = PredictionSliderScene(pm, PL)
    ev = pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (200, 300), "touch": False}
    )
    offset = s._offset_mouse_event(ev, dy=-48)
    assert offset.pos == (200, 252)


def _traced(scene):
    from tools.gallery import CANVAS_SIZE, TracingCanvas

    canvas = TracingCanvas(CANVAS_SIZE)
    scene.draw(canvas)
    return canvas


@pytest.mark.parametrize("end", ["max", "min"])
def test_slider_values_at_extremes_stay_in_the_panel(pm, end):
    from cognitive_data_arcade.games.prediction_slider import phase_a
    from cognitive_data_arcade.games.prediction_slider.scene import PredictionSliderScene
    from cognitive_data_arcade.ui.phase_bar import BAR_H
    from tools.gallery import _patched

    panel = pygame.Rect(0, BAR_H, phase_a._LEFT_W, 768 - BAR_H)
    with _patched():
        scene = PredictionSliderScene(pm, PL)
        phase = scene._phases[0]
        sliders = [phase._sl_n, phase._sl_sigma, phase._sl_slope]
        for sl in sliders:
            sl._value = sl._max if end == "max" else sl._min
        phase._regenerate()
        canvas = _traced(scene)
    values = {sl.value_text() for sl in sliders}
    drawn = [b for b in canvas.blits if b.text in values and b.rect[1] < BAR_H + 260]
    assert len(drawn) >= len(sliders)
    for b in drawn:
        assert panel.contains(pygame.Rect(b.rect)), (b.text, b.rect)
    assert phase_a._CHART_X >= phase_a._LEFT_W


def test_slider_drag_lands_under_the_pointer(pm):
    from cognitive_data_arcade.games.prediction_slider.scene import PredictionSliderScene
    from cognitive_data_arcade.ui.phase_bar import BAR_H

    scene = PredictionSliderScene(pm, PL)
    slider = scene._phases[0]._sl_slope
    end = (slider._x + slider._w, slider._track_y() + BAR_H)
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=end))
    assert slider.value == slider._max


def test_vertical_slider_value_is_off_the_line(pm):
    from cognitive_data_arcade.games.prediction_slider.scene import PredictionSliderScene
    from cognitive_data_arcade.ui.phase_bar import BAR_H
    from tools.gallery import _patched

    with _patched():
        scene = PredictionSliderScene(pm, PL)
        scene.handle_event(_right())
        phase = scene._phases[1]
        canvas = _traced(scene)
    for sl in phase._sliders:
        labels = [
            b
            for b in canvas.blits
            if b.text == sl.value_text() and abs(b.rect[1] - (sl._thumb_y() + BAR_H)) < 30
        ]
        assert labels, sl.value_text()
        for b in labels:
            left, _, w, _ = b.rect
            assert not left <= sl._x <= left + w, (b.text, b.rect, sl._x)


def test_confirm_button_clears_the_axis_label(pm):
    from cognitive_data_arcade.games.prediction_slider import phase_b
    from cognitive_data_arcade.games.prediction_slider.scene import PredictionSliderScene

    scene = PredictionSliderScene(pm, PL)
    scene.handle_event(_right())
    phase = scene._phases[1]
    # The chart's x-axis label is drawn inside the chart surface, along its bottom edge.
    assert not phase._action_rect().colliderect(phase_b._CHART_RECT)
    assert phase_b._CHART_RECT.bottom <= phase._action_rect().top


def test_baseline_values_are_readable(pm):
    from cognitive_data_arcade.games.prediction_slider.scene import PredictionSliderScene
    from tools.gallery import _patched, contrast_ratio

    with _patched():
        scene = PredictionSliderScene(pm, PL)
        scene.handle_event(_left())
        phase = scene._phases[2]
        canvas = _traced(scene)
    values = {f"{phase._base_slope:.3f}", f"{phase._base_r2:.3f}"}
    drawn = [b for b in canvas.blits if b.text in values]
    assert len(drawn) >= 2
    for b in drawn:
        assert contrast_ratio(b.color, b.bg) >= 4.5, (b.text, b.color, b.bg)


def test_prediction_sliders_sit_on_the_guide_lines(pm):
    """Each vertical slider is drawn over the dashed guide line the chart draws at its x."""
    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.games.prediction_slider import phase_b
    from cognitive_data_arcade.games.prediction_slider.scene import PredictionSliderScene

    scene = PredictionSliderScene(pm, PL)
    phase = scene._phases[1]
    chart = phase._scatter_surf
    top = phase_b._AX_TOP - phase_b._CHART_RECT.y + 4
    bottom = phase_b._AX_BOT - phase_b._CHART_RECT.y - 4
    bg = colors.SURFACE

    def ink(col: int) -> int:
        total = 0
        for y in range(top, bottom):
            r, g, b = tuple(chart.get_at((col, y)))[:3]
            total += abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2])
        return total

    for sl in phase._sliders:
        col = sl._x - phase_b._CHART_RECT.x
        best = max(range(col - 12, col + 13), key=ink)
        assert abs(best - col) <= 1, (sl._x, best + phase_b._CHART_RECT.x)


def _press_on_outlier(scene):
    from cognitive_data_arcade.games.prediction_slider import phase_c
    from cognitive_data_arcade.ui.phase_bar import BAR_H

    phase = scene._phases[2]
    ox, oy = phase_c._d2p(phase._out_x, phase._out_y)
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(ox, oy + BAR_H)))
    assert phase._dragging
    return phase


def _motion(pos, held: bool):
    buttons = (1, 0, 0) if held else (0, 0, 0)
    return pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(0, 0), buttons=buttons)


def test_outlier_drag_ends_on_a_phase_switch(pm):
    from cognitive_data_arcade.games.prediction_slider.scene import PredictionSliderScene

    scene = PredictionSliderScene(pm, PL)
    scene.handle_event(_left())  # phase C
    phase = _press_on_outlier(scene)
    before = (phase._out_x, phase._out_y)
    scene.handle_event(_right())
    scene.handle_event(_left())
    assert (phase._out_x, phase._out_y) == before
    scene.handle_event(_motion((700, 500), held=False))
    assert (phase._out_x, phase._out_y) == before
    assert not phase._dragging


def test_outlier_stops_after_a_release_in_the_bar(pm):
    from cognitive_data_arcade.games.prediction_slider.scene import PredictionSliderScene

    scene = PredictionSliderScene(pm, PL)
    scene.handle_event(_left())  # phase C
    phase = _press_on_outlier(scene)
    scene.handle_event(_motion((640, 20), held=True))  # dragged up into the bar
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(640, 20)))
    dropped = (phase._out_x, phase._out_y)
    scene.handle_event(_motion((700, 500), held=False))
    assert (phase._out_x, phase._out_y) == dropped
