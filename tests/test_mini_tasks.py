# tests/test_mini_tasks.py
from __future__ import annotations

from collections.abc import Callable

import pygame
import pytest

from cognitive_data_arcade.engine import fonts as _fonts_module
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.cognitive_dashboard.config import (
    FIXATION_MS,
    MINI_TRIALS,
    TIMEOUT_MS,
)
from cognitive_data_arcade.games.cognitive_dashboard.mini_tasks import (
    MiniFlankerScene,
    MiniGoNoGoScene,
    MiniRTScene,
    MiniStroopScene,
)
from cognitive_data_arcade.games.cognitive_dashboard.session import DashboardSession


@pytest.fixture(autouse=True)
def pg() -> None:
    pygame.init()
    _fonts_module._cache.clear()
    _fonts_module._found_name = None
    yield
    pygame.quit()


class _Stub(Scene):
    def handle_event(self, e: pygame.event.Event) -> None:
        pass

    def update(self, dt: float) -> None:
        pass

    def draw(self, s: pygame.Surface) -> None:
        pass

    def is_done(self) -> bool:
        return False


def _back() -> Callable[[], Scene]:
    return lambda: _Stub()


def _keydown(key: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, {"key": key, "mod": 0, "unicode": ""})


# ── MiniRTScene ──────────────────────────────────────────────────────────────


def test_mini_rt_not_done_initially() -> None:
    s = DashboardSession()
    scene = MiniRTScene(s, _back())
    assert not scene.is_done()


def test_mini_rt_done_after_all_trials() -> None:
    s = DashboardSession()
    scene = MiniRTScene(s, _back())
    for _ in range(MINI_TRIALS):
        scene.update(float(FIXATION_MS + 10))  # FIXATION → STIMULUS
        scene.handle_event(_keydown(pygame.K_SPACE))
        scene.update(500.0)  # FEEDBACK → next
    assert scene.is_done()
    assert s.rt is not None
    assert len(s.rt.rt_ms) == MINI_TRIALS
    assert all(c == "simple" for c in s.rt.condition)


def test_mini_rt_timeout_records_miss() -> None:
    s = DashboardSession()
    scene = MiniRTScene(s, _back())
    scene.update(float(FIXATION_MS + 10))  # FIXATION → STIMULUS
    scene.update(float(TIMEOUT_MS + 10))  # timeout
    scene.update(500.0)  # FEEDBACK → next trial
    # Not done yet — only 1 trial recorded
    assert not scene.is_done()


def test_mini_rt_draw_no_crash() -> None:
    s = DashboardSession()
    scene = MiniRTScene(s, _back())
    surf = pygame.Surface((1024, 768))
    scene.draw(surf)


# ── MiniStroopScene ──────────────────────────────────────────────────────────


def test_mini_stroop_conditions_balanced() -> None:
    s = DashboardSession()
    scene = MiniStroopScene(s, _back())
    for _ in range(MINI_TRIALS):
        scene.update(float(FIXATION_MS + 10))
        scene.handle_event(_keydown(pygame.K_r))
        scene.update(500.0)
    assert s.stroop is not None
    assert s.stroop.condition.count("congruent") == MINI_TRIALS // 2
    assert s.stroop.condition.count("incongruent") == MINI_TRIALS // 2


def test_mini_stroop_draw_no_crash() -> None:
    s = DashboardSession()
    scene = MiniStroopScene(s, _back())
    scene.draw(pygame.Surface((1024, 768)))


# ── MiniFlankerScene ─────────────────────────────────────────────────────────


def test_mini_flanker_conditions_balanced() -> None:
    s = DashboardSession()
    scene = MiniFlankerScene(s, _back())
    for _ in range(MINI_TRIALS):
        scene.update(float(FIXATION_MS + 10))
        scene.handle_event(_keydown(pygame.K_LEFT))
        scene.update(500.0)
    assert s.flanker is not None
    assert s.flanker.condition.count("congruent") == MINI_TRIALS // 2
    assert s.flanker.condition.count("incongruent") == MINI_TRIALS // 2


def test_mini_flanker_draw_no_crash() -> None:
    s = DashboardSession()
    scene = MiniFlankerScene(s, _back())
    scene.draw(pygame.Surface((1024, 768)))


# ── MiniGoNoGoScene ──────────────────────────────────────────────────────────


def test_mini_gonogo_conditions_count() -> None:
    s = DashboardSession()
    scene = MiniGoNoGoScene(s, _back())
    for _ in range(MINI_TRIALS):
        scene.update(float(FIXATION_MS + 10))
        scene.handle_event(_keydown(pygame.K_SPACE))
        scene.update(500.0)
    assert s.gonogo is not None
    assert s.gonogo.condition.count("go") == MINI_TRIALS - 2
    assert s.gonogo.condition.count("nogo") == 2


def test_mini_gonogo_draw_no_crash() -> None:
    s = DashboardSession()
    scene = MiniGoNoGoScene(s, _back())
    scene.draw(pygame.Surface((1024, 768)))


# ── Restyle guards (batch 3) ─────────────────────────────────────────────────


def _at_stimulus(scene: Scene) -> Scene:
    scene.update(float(FIXATION_MS))
    return scene


def _stroop_at(word: str, ink: str) -> MiniStroopScene:
    scene = MiniStroopScene(DashboardSession(), _back())
    scene._trials[0] = {"word": word, "ink": ink, "condition": "incongruent"}
    return _at_stimulus(scene)


def _flanker_at(arrows: str) -> MiniFlankerScene:
    scene = MiniFlankerScene(DashboardSession(), _back())
    scene._trials[0] = {"arrows": arrows, "direction": "left", "condition": "incongruent"}
    return _at_stimulus(scene)


def _gonogo_at(kind: str) -> MiniGoNoGoScene:
    scene = MiniGoNoGoScene(DashboardSession(), _back())
    scene._trials[0] = {"trial_type": kind}
    return _at_stimulus(scene)


def _reference(task: str) -> tuple[pygame.Surface, pygame.Rect]:
    """The stimulus as drawn before the restyle, on black, and the region to compare."""
    from cognitive_data_arcade.engine.fonts import get_font_px
    from tests.stimulus_pixels import black_canvas

    ref = black_canvas()
    centre = (512, 384)
    if task == "rt":
        pygame.draw.circle(ref, (240, 240, 240), centre, 80)
        return ref, pygame.Rect(432, 304, 161, 161)
    if task in ("stroop", "flanker"):
        text, color = ("ZIELONY", (231, 76, 60)) if task == "stroop" else (">><>>", (240, 240, 240))
        word = get_font_px(60, "semibold").render(text, True, color)
        ref.blit(word, (512 - word.get_width() // 2, 384 - word.get_height() // 2))
        return ref, pygame.Rect(212, 334, 600, 100)
    pygame.draw.circle(ref, (39, 174, 96), centre, 90)
    label = get_font_px(24, "semibold").render("Spacja", True, (240, 240, 240))
    ref.blit(label, (512 - label.get_width() // 2, 384 + 90 + 16))
    return ref, pygame.Rect(412, 284, 200, 250)


_STIMULUS_SCENES = {
    "rt": lambda: _at_stimulus(MiniRTScene(DashboardSession(), _back())),
    "stroop": lambda: _stroop_at("ZIELONY", "CZERWONY"),
    "flanker": lambda: _flanker_at(">><>>"),
    "gonogo": lambda: _gonogo_at("go"),
}


@pytest.mark.parametrize("task", sorted(_STIMULUS_SCENES))
def test_mini_task_stimuli_are_unchanged(task: str) -> None:
    """Each mini task keeps its stimulus font, size, colour and position (rule P7)."""
    from tests.stimulus_pixels import BlackFill, region_bytes

    scene = _STIMULUS_SCENES[task]()
    shown = BlackFill((1024, 768))
    scene.draw(shown)
    expected, region = _reference(task)
    assert region_bytes(shown, region) == region_bytes(expected, region)


def _traced(scene: Scene):
    from tools.gallery import CANVAS_SIZE, TracingCanvas

    canvas = TracingCanvas(CANVAS_SIZE)
    scene.draw(canvas)
    return canvas


@pytest.mark.parametrize("task", sorted(_STIMULUS_SCENES))
def test_mini_task_progress_reads_proba(task: str) -> None:
    from tools.gallery import _patched

    with _patched():
        texts = {b.text for b in _traced(_STIMULUS_SCENES[task]()).blits}
    assert f"Próba 1 / {MINI_TRIALS}" in texts


def test_mini_task_feedback_draws_a_mark() -> None:
    from cognitive_data_arcade.engine import colors
    from tools.gallery import _patched

    with _patched():
        scene = _flanker_at(">><>>")
        scene.handle_event(_keydown(pygame.K_RIGHT))  # wrong: the centre arrow points left
        canvas = _traced(scene)
    r = scene._mark_rect
    pixels = {
        tuple(canvas.get_at((x, y)))[:3]
        for x in range(r.left, r.right)
        for y in range(r.top, r.bottom)
    }
    assert colors.ERROR in pixels
    assert "BŁĄD" not in {b.text for b in canvas.blits}


def test_mini_stroop_footer_names_the_keys() -> None:
    from tools.gallery import _patched

    with _patched():
        texts = {b.text for b in _traced(_stroop_at("ZIELONY", "CZERWONY")).blits}
    assert {"R", "czerwony", "G", "zielony", "B", "niebieski"} <= texts
