# tests/test_hyp_scene.py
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


def _right_arrow():
    return pygame.event.Event(
        pygame.KEYDOWN, {"key": pygame.K_RIGHT, "mod": 0, "unicode": "", "scancode": 0}
    )


def _left_arrow():
    return pygame.event.Event(
        pygame.KEYDOWN, {"key": pygame.K_LEFT, "mod": 0, "unicode": "", "scancode": 0}
    )


def test_scene_init_no_crash(pm):
    from cognitive_data_arcade.games.hypothesis_arena.scene import HypothesisArenaScene

    s = HypothesisArenaScene(pm, PL)
    assert s is not None


def test_scene_not_done_initially(pm):
    from cognitive_data_arcade.games.hypothesis_arena.scene import HypothesisArenaScene

    s = HypothesisArenaScene(pm, PL)
    assert not s.is_done()


def test_right_arrow_advances_phase(pm):
    from cognitive_data_arcade.games.hypothesis_arena.scene import HypothesisArenaScene

    s = HypothesisArenaScene(pm, PL)
    assert s._phase_idx == 0
    s.handle_event(_right_arrow())
    assert s._phase_idx == 1


def test_left_arrow_wraps_to_phase_3(pm):
    from cognitive_data_arcade.games.hypothesis_arena.scene import HypothesisArenaScene

    s = HypothesisArenaScene(pm, PL)
    s.handle_event(_left_arrow())
    assert s._phase_idx == 2


def test_right_arrow_wraps_from_3_to_1(pm):
    from cognitive_data_arcade.games.hypothesis_arena.scene import HypothesisArenaScene

    s = HypothesisArenaScene(pm, PL)
    s._phase_idx = 2
    s.handle_event(_right_arrow())
    assert s._phase_idx == 0


def test_draw_all_phases_no_crash(pm):
    from cognitive_data_arcade.games.hypothesis_arena.scene import HypothesisArenaScene

    s = HypothesisArenaScene(pm, PL)
    surf = pygame.Surface((1024, 720))
    for _ in range(3):
        s.draw(surf)
        s.handle_event(_right_arrow())


def test_mouse_event_offset(pm):
    from cognitive_data_arcade.games.hypothesis_arena.scene import HypothesisArenaScene

    s = HypothesisArenaScene(pm, PL)
    ev = pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (100, 200), "touch": False}
    )
    offset = s._offset_mouse_event(ev, dy=-48)
    assert offset.pos == (100, 200 - 48)


def _scene(pm):
    from cognitive_data_arcade.games.hypothesis_arena.scene import HypothesisArenaScene

    return HypothesisArenaScene(pm, PL)


def _wheel(y: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=y, flipped=False)


@pytest.mark.parametrize("end", ["max", "min"])
def test_slider_values_at_extremes_stay_in_the_panel(pm, end):
    from cognitive_data_arcade.games.hypothesis_arena import phase_a
    from cognitive_data_arcade.ui.phase_bar import BAR_H
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched

    panel = pygame.Rect(0, BAR_H, phase_a._LEFT_W, 768 - BAR_H)
    with _patched():
        scene = _scene(pm)
        phase = scene._phases[0]
        sliders = [phase._sl_n, phase._sl_d]
        for sl in sliders:
            sl._value = sl._max if end == "max" else sl._min
        canvas = TracingCanvas(CANVAS_SIZE)
        scene.draw(canvas)
    values = {sl.value_text() for sl in sliders}
    drawn = [b for b in canvas.blits if b.text in values and b.rect[0] < phase_a._LEFT_W]
    assert len(drawn) >= len(sliders)
    for b in drawn:
        assert panel.contains(pygame.Rect(b.rect)), (b.text, b.rect)


def test_slider_drag_lands_under_the_pointer(pm):
    from cognitive_data_arcade.ui.phase_bar import BAR_H

    scene = _scene(pm)
    slider = scene._phases[0]._sl_n
    end = (slider._x + slider._w, slider._track_y() + BAR_H)
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=end))
    assert slider.value == slider._max


def test_scroll_clamps_at_both_ends(pm):
    scene = _scene(pm)
    phase = scene._phases[0]
    scene.handle_event(_wheel(5))
    assert phase._scroll_y == 0
    for _ in range(20):
        scene.handle_event(_wheel(-5))
    assert phase._scroll_y == phase._max_scroll() > 0


def test_scrollbar_thumb_reaches_the_bottom(pm):
    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.games.hypothesis_arena import phase_a
    from cognitive_data_arcade.ui.phase_bar import BAR_H

    scene = _scene(pm)
    phase = scene._phases[0]
    assert phase._scrollbar_rect().top == phase_a._SCROLL_TRACK.top
    phase._scroll_y = phase._max_scroll()
    thumb = phase._scrollbar_rect()
    assert thumb.bottom == phase_a._SCROLL_TRACK.bottom
    surf = pygame.Surface((1024, 768))
    scene.draw(surf)
    assert tuple(surf.get_at((thumb.centerx, thumb.centery + BAR_H)))[:3] == colors.TEXT_3


def test_error_matrix_marks_decisions(pm):
    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.games.hypothesis_arena import phase_c
    from cognitive_data_arcade.ui.phase_bar import BAR_H
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched, contrast_ratio

    with _patched():
        scene = _scene(pm)
        scene._phase_idx = 2
        canvas = TracingCanvas(CANVAS_SIZE)
        scene.draw(canvas)
    cells = [r.move(0, BAR_H) for r in phase_c._cell_rects()]
    bars = [tuple(canvas.get_at((c.x + 12, c.y + 1)))[:3] for c in cells]
    assert bars == [colors.ERROR, colors.DONE, colors.DONE, colors.ERROR]
    captions = [b for b in canvas.blits if any(c.contains(pygame.Rect(b.rect)) for c in cells)]
    assert len(captions) >= 8
    for b in captions:
        assert contrast_ratio(b.color, b.bg) >= 4.5, (b.text, b.color, b.bg)


def test_alpha_choice_is_segmented(pm):
    from cognitive_data_arcade.ui.phase_bar import BAR_H

    scene = _scene(pm)
    alpha = scene._phases[0]._alpha_btn
    x, y = alpha.segments[0].center
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(x, y + BAR_H)))
    assert alpha.value == 0.01
