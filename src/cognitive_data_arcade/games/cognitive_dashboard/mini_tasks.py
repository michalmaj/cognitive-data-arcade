from __future__ import annotations

import enum
import random
from collections.abc import Callable

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.cognitive_dashboard.config import (
    FEEDBACK_MS,
    FIXATION_MS,
    MINI_TRIALS,
    TIMEOUT_MS,
)
from cognitive_data_arcade.games.cognitive_dashboard.session import DashboardSession, TaskResult
from cognitive_data_arcade.ui.widgets import KeyItem, draw_key_hints, draw_mark, draw_trial_progress

_W, _H = 1024, 768
_FOOTER_Y = _H - 28
_MARK = 40

# Stimulus colours keep their exact look (they are the experiment, not the interface).
_STIM_WHITE = (240, 240, 240)
_STIM_RED = (231, 76, 60)
_STIM_GREEN = (39, 174, 96)
_STIM_BLUE = (52, 152, 219)


def _draw_frame(surface: pygame.Surface, trial_idx: int, hints: tuple[KeyItem, ...]) -> None:
    """CANVAS, the "Próba n / 8" progress bar on top and the task's keys at the bottom."""
    surface.fill(colors.CANVAS)
    label = f"Próba {min(trial_idx + 1, MINI_TRIALS)} / {MINI_TRIALS}"
    draw_trial_progress(surface, trial_idx, MINI_TRIALS, label)
    draw_key_hints(surface, (_W // 2, _FOOTER_Y), hints)


def _draw_fixation(surface: pygame.Surface) -> None:
    fix = get_font_px(45, "semibold").render("+", True, colors.TEXT_3)
    surface.blit(fix, (_W // 2 - fix.get_width() // 2, _H // 2 - fix.get_height() // 2))


def _draw_feedback(surface: pygame.Surface, correct: bool, rt_ms: float) -> pygame.Rect:
    """A drawn check or cross, then the RT in TEXT, or "Za wolno" in ERROR after a timeout.

    A correct trial without a key press (a withheld no-go) shows the mark alone.
    Returns the mark's rect.
    """
    if rt_ms > 0:
        text = get_font_px(36, "semibold").render(f"{rt_ms:.0f} ms", True, colors.TEXT)
    elif not correct:
        text = get_font_px(36, "semibold").render("Za wolno", True, colors.ERROR)
    else:
        text = None
    group_w = _MARK + (16 + text.get_width() if text else 0)
    left = _W // 2 - group_w // 2
    cy = _H // 2
    mark = pygame.Rect(left, cy - _MARK // 2, _MARK, _MARK)
    draw_mark(surface, mark, correct)
    if text:
        surface.blit(text, (left + _MARK + 16, cy - text.get_height() // 2))
    return mark


class _Phase(enum.Enum):
    FIXATION = "fixation"
    STIMULUS = "stimulus"
    FEEDBACK = "feedback"


# ── MiniRTScene ───────────────────────────────────────────────────────────────


class MiniRTScene(Scene):
    _CIRCLE_R = 80

    def __init__(self, session: DashboardSession, back_factory: Callable[[], Scene]) -> None:
        self._session = session
        self._back_factory = back_factory
        self._phase = _Phase.FIXATION
        self._timer = 0.0
        self._trial_idx = 0
        self._rt_ms: list[float] = []
        self._correct: list[bool] = []
        self._last_correct = True
        self._rt_start = 0
        self._done = False
        self._next: Scene | None = None
        self._mark_rect = pygame.Rect(0, 0, 0, 0)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if self._phase == _Phase.STIMULUS and event.key == pygame.K_SPACE:
            rt = float(pygame.time.get_ticks() - self._rt_start)
            self._record(rt, True)

    def update(self, dt_ms: float) -> None:
        self._timer += dt_ms
        if self._phase == _Phase.FIXATION and self._timer >= FIXATION_MS:
            self._phase = _Phase.STIMULUS
            self._timer = 0.0
            self._rt_start = pygame.time.get_ticks()
        elif self._phase == _Phase.STIMULUS and self._timer >= TIMEOUT_MS:
            self._record(-1.0, False)
        elif self._phase == _Phase.FEEDBACK and self._timer >= FEEDBACK_MS:
            self._advance()

    def _record(self, rt: float, correct: bool) -> None:
        self._rt_ms.append(rt)
        self._correct.append(correct)
        self._last_correct = correct
        self._phase = _Phase.FEEDBACK
        self._timer = 0.0

    def _advance(self) -> None:
        self._trial_idx += 1
        if self._trial_idx >= MINI_TRIALS:
            self._session.rt = TaskResult(
                rt_ms=self._rt_ms,
                correct=self._correct,
                condition=["simple"] * MINI_TRIALS,
            )
            self._next = self._back_factory()
            self._done = True
        else:
            self._phase = _Phase.FIXATION
            self._timer = 0.0

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next

    def draw(self, surface: pygame.Surface) -> None:
        _draw_frame(surface, self._trial_idx, (("Spacja", "gdy pojawi się koło"),))
        if self._phase == _Phase.FIXATION:
            _draw_fixation(surface)
        elif self._phase == _Phase.STIMULUS:
            pygame.draw.circle(surface, _STIM_WHITE, (_W // 2, _H // 2), self._CIRCLE_R)
        elif self._phase == _Phase.FEEDBACK:
            self._mark_rect = _draw_feedback(surface, self._last_correct, self._rt_ms[-1])


# ── MiniStroopScene ───────────────────────────────────────────────────────────

_STROOP_WORDS = ["CZERWONY", "ZIELONY", "NIEBIESKI"]
_STROOP_RGB = {
    "CZERWONY": _STIM_RED,
    "ZIELONY": _STIM_GREEN,
    "NIEBIESKI": _STIM_BLUE,
}
_STROOP_KEY = {
    "CZERWONY": pygame.K_r,
    "ZIELONY": pygame.K_g,
    "NIEBIESKI": pygame.K_b,
}
_CONGRUENT_TRIALS = [
    ("CZERWONY", "CZERWONY"),
    ("ZIELONY", "ZIELONY"),
    ("NIEBIESKI", "NIEBIESKI"),
    ("CZERWONY", "CZERWONY"),
]
_INCONGRUENT_TRIALS = [
    ("CZERWONY", "ZIELONY"),
    ("ZIELONY", "NIEBIESKI"),
    ("NIEBIESKI", "CZERWONY"),
    ("ZIELONY", "CZERWONY"),
]


def _make_stroop_trials() -> list[dict]:
    assert len(_CONGRUENT_TRIALS) + len(_INCONGRUENT_TRIALS) == MINI_TRIALS
    trials = [{"word": w, "ink": i, "condition": "congruent"} for w, i in _CONGRUENT_TRIALS] + [
        {"word": w, "ink": i, "condition": "incongruent"} for w, i in _INCONGRUENT_TRIALS
    ]
    random.shuffle(trials)
    return trials


class MiniStroopScene(Scene):
    def __init__(self, session: DashboardSession, back_factory: Callable[[], Scene]) -> None:
        self._session = session
        self._back_factory = back_factory
        self._trials = _make_stroop_trials()
        self._phase = _Phase.FIXATION
        self._timer = 0.0
        self._trial_idx = 0
        self._rt_ms: list[float] = []
        self._correct: list[bool] = []
        self._condition: list[str] = []
        self._last_correct = True
        self._rt_start = 0
        self._done = False
        self._next: Scene | None = None
        self._mark_rect = pygame.Rect(0, 0, 0, 0)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if self._phase != _Phase.STIMULUS:
            return
        t = self._trials[self._trial_idx]
        correct_key = _STROOP_KEY[t["ink"]]
        if event.key in (_STROOP_KEY[w] for w in _STROOP_WORDS):
            rt = float(pygame.time.get_ticks() - self._rt_start)
            self._record(rt, event.key == correct_key, t["condition"])

    def update(self, dt_ms: float) -> None:
        self._timer += dt_ms
        if self._phase == _Phase.FIXATION and self._timer >= FIXATION_MS:
            self._phase = _Phase.STIMULUS
            self._timer = 0.0
            self._rt_start = pygame.time.get_ticks()
        elif self._phase == _Phase.STIMULUS and self._timer >= TIMEOUT_MS:
            t = self._trials[self._trial_idx]
            self._record(-1.0, False, t["condition"])
        elif self._phase == _Phase.FEEDBACK and self._timer >= FEEDBACK_MS:
            self._advance()

    def _record(self, rt: float, correct: bool, condition: str) -> None:
        self._rt_ms.append(rt)
        self._correct.append(correct)
        self._condition.append(condition)
        self._last_correct = correct
        self._phase = _Phase.FEEDBACK
        self._timer = 0.0

    def _advance(self) -> None:
        self._trial_idx += 1
        if self._trial_idx >= MINI_TRIALS:
            self._session.stroop = TaskResult(
                rt_ms=self._rt_ms,
                correct=self._correct,
                condition=self._condition,
            )
            self._next = self._back_factory()
            self._done = True
        else:
            self._phase = _Phase.FIXATION
            self._timer = 0.0

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next

    def draw(self, surface: pygame.Surface) -> None:
        hints = (("R", "czerwony"), ("G", "zielony"), ("B", "niebieski"))
        _draw_frame(surface, self._trial_idx, hints)
        if self._phase == _Phase.FIXATION:
            _draw_fixation(surface)
        elif self._phase == _Phase.STIMULUS:
            t = self._trials[self._trial_idx]
            word = get_font_px(60, "semibold").render(t["word"], True, _STROOP_RGB[t["ink"]])
            surface.blit(word, (_W // 2 - word.get_width() // 2, _H // 2 - word.get_height() // 2))
        elif self._phase == _Phase.FEEDBACK:
            self._mark_rect = _draw_feedback(surface, self._last_correct, self._rt_ms[-1])


# ── MiniFlankerScene ──────────────────────────────────────────────────────────

_FLANKER_TRIALS = [
    {"arrows": "<<<<<", "direction": "left", "condition": "congruent"},
    {"arrows": ">>>>>", "direction": "right", "condition": "congruent"},
    {"arrows": "<<<<<", "direction": "left", "condition": "congruent"},
    {"arrows": ">>>>>", "direction": "right", "condition": "congruent"},
    {"arrows": ">><>>", "direction": "left", "condition": "incongruent"},
    {"arrows": "<<><<", "direction": "right", "condition": "incongruent"},
    {"arrows": ">><>>", "direction": "left", "condition": "incongruent"},
    {"arrows": "<<><<", "direction": "right", "condition": "incongruent"},
]


def _make_flanker_trials() -> list[dict]:
    assert len(_FLANKER_TRIALS) == MINI_TRIALS
    trials = list(_FLANKER_TRIALS)
    random.shuffle(trials)
    return trials


class MiniFlankerScene(Scene):
    def __init__(self, session: DashboardSession, back_factory: Callable[[], Scene]) -> None:
        self._session = session
        self._back_factory = back_factory
        self._trials = _make_flanker_trials()
        self._phase = _Phase.FIXATION
        self._timer = 0.0
        self._trial_idx = 0
        self._rt_ms: list[float] = []
        self._correct: list[bool] = []
        self._condition: list[str] = []
        self._last_correct = True
        self._rt_start = 0
        self._done = False
        self._next: Scene | None = None
        self._mark_rect = pygame.Rect(0, 0, 0, 0)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if self._phase != _Phase.STIMULUS:
            return
        if event.key not in (pygame.K_LEFT, pygame.K_RIGHT):
            return
        t = self._trials[self._trial_idx]
        correct_key = pygame.K_LEFT if t["direction"] == "left" else pygame.K_RIGHT
        rt = float(pygame.time.get_ticks() - self._rt_start)
        self._record(rt, event.key == correct_key, t["condition"])

    def update(self, dt_ms: float) -> None:
        self._timer += dt_ms
        if self._phase == _Phase.FIXATION and self._timer >= FIXATION_MS:
            self._phase = _Phase.STIMULUS
            self._timer = 0.0
            self._rt_start = pygame.time.get_ticks()
        elif self._phase == _Phase.STIMULUS and self._timer >= TIMEOUT_MS:
            t = self._trials[self._trial_idx]
            self._record(-1.0, False, t["condition"])
        elif self._phase == _Phase.FEEDBACK and self._timer >= FEEDBACK_MS:
            self._advance()

    def _record(self, rt: float, correct: bool, condition: str) -> None:
        self._rt_ms.append(rt)
        self._correct.append(correct)
        self._condition.append(condition)
        self._last_correct = correct
        self._phase = _Phase.FEEDBACK
        self._timer = 0.0

    def _advance(self) -> None:
        self._trial_idx += 1
        if self._trial_idx >= MINI_TRIALS:
            self._session.flanker = TaskResult(
                rt_ms=self._rt_ms,
                correct=self._correct,
                condition=self._condition,
            )
            self._next = self._back_factory()
            self._done = True
        else:
            self._phase = _Phase.FIXATION
            self._timer = 0.0

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next

    def draw(self, surface: pygame.Surface) -> None:
        hints = (("←", "środkowa w lewo"), ("→", "środkowa w prawo"))
        _draw_frame(surface, self._trial_idx, hints)
        if self._phase == _Phase.FIXATION:
            _draw_fixation(surface)
        elif self._phase == _Phase.STIMULUS:
            t = self._trials[self._trial_idx]
            arrows = get_font_px(60, "semibold").render(t["arrows"], True, _STIM_WHITE)
            x = _W // 2 - arrows.get_width() // 2
            surface.blit(arrows, (x, _H // 2 - arrows.get_height() // 2))
        elif self._phase == _Phase.FEEDBACK:
            self._mark_rect = _draw_feedback(surface, self._last_correct, self._rt_ms[-1])


# ── MiniGoNoGoScene ───────────────────────────────────────────────────────────


def _make_gonogo_trials() -> list[dict]:
    trials = [{"trial_type": "go"} for _ in range(MINI_TRIALS - 2)] + [
        {"trial_type": "nogo"} for _ in range(2)
    ]
    random.shuffle(trials)
    return trials


class MiniGoNoGoScene(Scene):
    _CIRCLE_R = 90

    def __init__(self, session: DashboardSession, back_factory: Callable[[], Scene]) -> None:
        self._session = session
        self._back_factory = back_factory
        self._trials = _make_gonogo_trials()
        self._phase = _Phase.FIXATION
        self._timer = 0.0
        self._trial_idx = 0
        self._rt_ms: list[float] = []
        self._correct: list[bool] = []
        self._condition: list[str] = []
        self._last_correct = True
        self._rt_start = 0
        self._done = False
        self._next: Scene | None = None
        self._mark_rect = pygame.Rect(0, 0, 0, 0)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if self._phase != _Phase.STIMULUS:
            return
        if event.key != pygame.K_SPACE:
            return
        t = self._trials[self._trial_idx]
        rt = float(pygame.time.get_ticks() - self._rt_start)
        correct = t["trial_type"] == "go"
        self._record(rt, correct, t["trial_type"])

    def update(self, dt_ms: float) -> None:
        self._timer += dt_ms
        if self._phase == _Phase.FIXATION and self._timer >= FIXATION_MS:
            self._phase = _Phase.STIMULUS
            self._timer = 0.0
            self._rt_start = pygame.time.get_ticks()
        elif self._phase == _Phase.STIMULUS and self._timer >= TIMEOUT_MS:
            t = self._trials[self._trial_idx]
            correct = t["trial_type"] == "nogo"
            self._record(-1.0, correct, t["trial_type"])
        elif self._phase == _Phase.FEEDBACK and self._timer >= FEEDBACK_MS:
            self._advance()

    def _record(self, rt: float, correct: bool, condition: str) -> None:
        self._rt_ms.append(rt)
        self._correct.append(correct)
        self._condition.append(condition)
        self._last_correct = correct
        self._phase = _Phase.FEEDBACK
        self._timer = 0.0

    def _advance(self) -> None:
        self._trial_idx += 1
        if self._trial_idx >= MINI_TRIALS:
            self._session.gonogo = TaskResult(
                rt_ms=self._rt_ms,
                correct=self._correct,
                condition=self._condition,
            )
            self._next = self._back_factory()
            self._done = True
        else:
            self._phase = _Phase.FIXATION
            self._timer = 0.0

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next

    def draw(self, surface: pygame.Surface) -> None:
        _draw_frame(surface, self._trial_idx, (("Spacja", "tylko przy zielonym kole"),))
        cx, cy = _W // 2, _H // 2
        if self._phase == _Phase.FIXATION:
            _draw_fixation(surface)
        elif self._phase == _Phase.STIMULUS:
            # The circle and the label under it are the stimulus: their look is unchanged.
            t = self._trials[self._trial_idx]
            go = t["trial_type"] == "go"
            pygame.draw.circle(surface, _STIM_GREEN if go else _STIM_RED, (cx, cy), self._CIRCLE_R)
            label = "Spacja" if go else "NIE NACISKAJ"
            lbl = get_font_px(24, "semibold").render(label, True, _STIM_WHITE)
            surface.blit(lbl, (cx - lbl.get_width() // 2, cy + self._CIRCLE_R + 16))
        elif self._phase == _Phase.FEEDBACK:
            self._mark_rect = _draw_feedback(surface, self._last_correct, self._rt_ms[-1])
