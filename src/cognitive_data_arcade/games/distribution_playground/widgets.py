# src/cognitive_data_arcade/games/distribution_playground/widgets.py
from __future__ import annotations

from dataclasses import dataclass

import pygame

from cognitive_data_arcade.ui.widgets import (
    SLIDER_TRACK_OFFSET,
    draw_segmented,
    draw_slider,
    segmented_layout,
)

_THUMB_R = 8
_SLIDER_W = 240
_SLIDER_HIT_H = 42


@dataclass
class SliderSpec:
    label: str
    min_val: int
    max_val: int
    default: int
    step: int


class Slider:
    """A mouse-driven integer slider drawn with the shared look (always active)."""

    def __init__(self, spec: SliderSpec, x: int, y: int, w: int = _SLIDER_W) -> None:
        self._spec = spec
        self._x, self._y, self._w = x, y, w
        self._value = spec.default
        self._dragging = False
        self.focused: bool = False
        self.rect = pygame.Rect(x - 6, y - 2, w + 12, _SLIDER_HIT_H)

    @property
    def value(self) -> int:
        return self._value

    def set_value(self, v: int) -> None:
        self._value = max(self._spec.min_val, min(self._spec.max_val, v))

    def value_text(self) -> str:
        return str(self._value)

    def _fraction(self) -> float:
        return (self._value - self._spec.min_val) / max(1, self._spec.max_val - self._spec.min_val)

    def _track_y(self) -> int:
        return self._y + SLIDER_TRACK_OFFSET

    def _set_from_pixel(self, px: int) -> None:
        ratio = (px - self._x) / max(1, self._w)
        steps = round(ratio * (self._spec.max_val - self._spec.min_val) / self._spec.step)
        raw = self._spec.min_val + steps * self._spec.step
        self._value = max(self._spec.min_val, min(self._spec.max_val, raw))

    def handle_mousedown(self, pos: tuple[int, int]) -> bool:
        px, py = pos
        ty = self._track_y()
        if self._x <= px <= self._x + self._w and abs(py - ty) <= _THUMB_R + 6:
            self._set_from_pixel(px)
            self._dragging = True
            self.focused = True
            return True
        return False

    def handle_mousemotion(self, pos: tuple[int, int], buttons: tuple) -> bool:
        if not buttons[0]:
            self._dragging = False
            return False
        if not self._dragging:
            return False
        old = self._value
        self._set_from_pixel(pos[0])
        return self._value != old

    def draw(self, surface: pygame.Surface) -> None:
        draw_slider(
            surface,
            (self._x, self._y),
            self._w,
            self._fraction(),
            self._spec.label,
            self.value_text(),
        )


_SHAPES = [
    ("normal", "Normalny"),
    ("uniform", "Jednostajny"),
    ("exgaussian", "Ex-Gaussian"),
]
SHAPE_NAMES = dict(_SHAPES)


class ShapeTab:
    """Segmented control for the distribution shape, centred in a *w* px wide strip."""

    def __init__(self, x: int, y: int, w: int) -> None:
        labels = [label for _, label in _SHAPES]
        track, _ = segmented_layout(labels, (0, 0))
        self._track, self._rects = segmented_layout(labels, (x + (w - track.w) // 2, y))
        self._selected = 0

    @property
    def dist_type(self) -> str:
        return _SHAPES[self._selected][0]

    @property
    def rect(self) -> pygame.Rect:
        return self._track

    def select(self, dist_type: str) -> None:
        for i, (dt, _) in enumerate(_SHAPES):
            if dt == dist_type:
                self._selected = i
                return

    def handle_mousedown(self, pos: tuple[int, int]) -> bool:
        for i, rect in enumerate(self._rects):
            if rect.collidepoint(pos):
                self._selected = i
                return True
        return False

    def draw(self, surface: pygame.Surface) -> None:
        draw_segmented(
            surface, self._track, self._rects, [lbl for _, lbl in _SHAPES], self._selected
        )
