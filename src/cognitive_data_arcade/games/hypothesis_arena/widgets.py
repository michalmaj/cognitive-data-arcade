from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.ui.widgets import (
    SLIDER_TRACK_OFFSET,
    draw_segmented,
    draw_slider,
    segmented_layout,
)

_LABEL_PX = 13
_LABEL_GAP = 20  # from the "Alfa" label's top to the segmented track
_MINUS = "−"


class _FloatSlider:
    def __init__(
        self,
        label: str,
        min_v: float,
        max_v: float,
        default: float,
        step: float,
        x: int,
        y: int,
        w: int,
        fmt: str = ".2f",
    ) -> None:
        self._label = label
        self._min = min_v
        self._max = max_v
        self._step = step
        self._value = default
        self._x, self._y, self._w = x, y, w
        self._fmt = fmt
        self._dragging = False
        self.rect = pygame.Rect(x - 6, y - 2, w + 12, 42)

    @property
    def value(self) -> float:
        return self._value

    def _thumb_x(self) -> int:
        ratio = (self._value - self._min) / max(1e-9, self._max - self._min)
        return self._x + round(ratio * self._w)

    def _track_y(self) -> int:
        return self._y + SLIDER_TRACK_OFFSET

    def _set_from_pixel(self, px: int) -> None:
        ratio = (px - self._x) / max(1, self._w)
        steps = round(ratio * (self._max - self._min) / self._step)
        raw = self._min + steps * self._step
        self._value = max(self._min, min(self._max, raw))

    def handle_mousedown(self, pos: tuple[int, int]) -> bool:
        px, py = pos
        ty = self._track_y()
        if self._x <= px <= self._x + self._w and abs(py - ty) <= 14:
            self._set_from_pixel(px)
            self._dragging = True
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

    def value_text(self) -> str:
        return format(self._value, self._fmt).replace("-", _MINUS)

    def draw(self, surface: pygame.Surface) -> None:
        frac = (self._value - self._min) / max(1e-9, self._max - self._min)
        draw_slider(surface, (self._x, self._y), self._w, frac, self._label, self.value_text())


class _AlphaButtons:
    """The alfa choice: a "Alfa" label over segmented 0.01 / 0.05 / 0.1 tabs."""

    _ALPHAS = [0.01, 0.05, 0.10]

    def __init__(self, x: int, y: int) -> None:
        self._x, self._y = x, y
        self._selected = 1  # default: 0.05
        self._labels = [f"{a:g}" for a in self._ALPHAS]
        self.track, self.segments = segmented_layout(self._labels, (x, y + _LABEL_GAP))
        self.rect = pygame.Rect(x, y, self.track.w, self.track.bottom - y)

    @property
    def value(self) -> float:
        return self._ALPHAS[self._selected]

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return False
        for i, seg in enumerate(self.segments):
            if seg.collidepoint(event.pos) and self._selected != i:
                self._selected = i
                return True
        return False

    def draw(self, surface: pygame.Surface) -> None:
        label = get_font_px(_LABEL_PX, "medium").render("Alfa", True, colors.TEXT_2)
        surface.blit(label, (self._x, self._y))
        draw_segmented(surface, self.track, self.segments, self._labels, self._selected)
