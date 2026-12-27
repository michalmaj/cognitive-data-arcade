from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.ui.widgets import SLIDER_TRACK_OFFSET, draw_slider

_MINUS = "−"
_VALUE_PX = 13
_THUMB_R = 9
_LABEL_GAP = 6  # between the vertical slider's thumb and its value label


class _FloatSlider:
    """Horizontal slider drawn with the shared ``draw_slider``."""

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


class _VerticalSlider:
    """Vertical prediction slider for Phase B overlay on scatter plot.
    x_px: fixed screen x (center of slider)
    y_top_px / y_bot_px: track extent in inner surface coords
    y_min / y_max: data space range
    """

    def __init__(
        self,
        x_px: int,
        y_top_px: int,
        y_bot_px: int,
        y_min: float,
        y_max: float,
    ) -> None:
        self._x = x_px
        self._y_top = y_top_px
        self._y_bot = y_bot_px
        self._y_min = y_min
        self._y_max = y_max
        self._value = (y_min + y_max) / 2.0
        self._dragging = False
        self.rect = pygame.Rect(x_px - 22, y_top_px, 44, y_bot_px - y_top_px)

    @property
    def value(self) -> float:
        return self._value

    def _thumb_y(self) -> int:
        ratio = (self._value - self._y_min) / max(1e-9, self._y_max - self._y_min)
        return self._y_bot - round(ratio * (self._y_bot - self._y_top))

    def _set_from_pixel(self, py: int) -> None:
        ratio = (self._y_bot - py) / max(1, self._y_bot - self._y_top)
        self._value = self._y_min + ratio * (self._y_max - self._y_min)
        self._value = max(self._y_min, min(self._y_max, self._value))

    def handle_mousedown(self, pos: tuple[int, int]) -> bool:
        px, py = pos
        ty = self._thumb_y()
        in_track = self._y_top <= py <= self._y_bot
        if abs(px - self._x) <= 22 and in_track and abs(py - ty) <= 14:
            self._set_from_pixel(py)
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
        self._set_from_pixel(pos[1])
        return self._value != old

    def value_text(self) -> str:
        return f"{self._value:.1f}".replace("-", _MINUS)

    def draw(self, surface: pygame.Surface) -> None:
        top, bot = self._y_top, self._y_bot
        pygame.draw.line(surface, colors.SURFACE_2, (self._x, top), (self._x, bot), 4)
        ty = self._thumb_y()
        pygame.draw.line(surface, colors.ACCENT, (self._x, ty), (self._x, bot), 4)
        pygame.draw.circle(surface, colors.ACCENT, (self._x, ty), _THUMB_R)
        # The value sits beside the thumb, clear of the line it slides on.
        label = get_font_px(_VALUE_PX, "medium").render(self.value_text(), True, colors.TEXT)
        ly = max(top, min(ty - label.get_height() // 2, bot - label.get_height()))
        surface.blit(label, (self._x + _THUMB_R + _LABEL_GAP, ly))
