from __future__ import annotations

import numpy as np
import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.ui.widgets import SLIDER_TRACK_OFFSET, draw_slider

DOT_RADIUS = 6
# Class 0 warm, class 1 cool, as before the restyle; told apart by colour-blind students too.
CLASS_COLORS: tuple[colors.RGB, colors.RGB] = (colors.PUZZLE, colors.LAB)
_HIT_H = 20  # the slider's rect: the track's row, 20 px tall
_GRAB_X = 10  # a press this far past either end of the track still grabs the thumb


def draw_points(
    surface: pygame.Surface,
    plot: pygame.Rect,
    X: np.ndarray,
    y: np.ndarray,
    is_test: np.ndarray,
) -> None:
    """The points in *plot*: training points as circles, test points as outlined squares."""
    r = DOT_RADIUS
    for i, (px, py) in enumerate(X):
        cx, cy = round(plot.x + px * plot.w), round(plot.y + py * plot.h)
        color = CLASS_COLORS[int(y[i])]
        if is_test[i]:
            square = pygame.Rect(cx - r, cy - r, 2 * r + 1, 2 * r + 1)
            pygame.draw.rect(surface, color, square)
            pygame.draw.rect(surface, colors.TEXT, square, 1)
        else:
            pygame.draw.circle(surface, color, (cx, cy), r)


class SliderWidget:
    """Horizontal integer slider from min_val to max_val; *rect* is the track's row."""

    def __init__(
        self,
        rect: pygame.Rect,
        min_val: int,
        max_val: int,
        value: int,
    ) -> None:
        self.rect = rect
        self.min_val = min_val
        self.max_val = max_val
        self._value = max(min_val, min(max_val, value))
        self._dragging = False

    @classmethod
    def on_track(
        cls, x: int, track_y: int, width: int, min_val: int, max_val: int, value: int
    ) -> SliderWidget:
        """A slider whose track starts at *x* and runs along the row centred on *track_y*."""
        return cls(pygame.Rect(x, track_y - _HIT_H // 2, width, _HIT_H), min_val, max_val, value)

    @property
    def value(self) -> int:
        return self._value

    @property
    def frac(self) -> float:
        return (self._value - self.min_val) / max(self.max_val - self.min_val, 1)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # Only a press on the track (or its thumb past either end) grabs the slider.
            x, y = event.pos
            on_x = self.rect.x - _GRAB_X <= x <= self.rect.right + _GRAB_X
            if on_x and abs(y - self.rect.centery) <= 20:
                self._dragging = True
                self._update_from_x(event.pos[0])
        elif event.type == pygame.MOUSEMOTION and self._dragging and event.buttons[0]:
            self._update_from_x(event.pos[0])
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._dragging = False

    def _update_from_x(self, x: int) -> None:
        ratio = (x - self.rect.x) / max(self.rect.w, 1)
        ratio = max(0.0, min(1.0, ratio))
        self._value = round(self.min_val + ratio * (self.max_val - self.min_val))

    def draw(self, surface: pygame.Surface, label: str, value_text: str) -> None:
        """The shared slider: *label* above the track, *value_text* after its end."""
        pos = (self.rect.x, self.rect.centery - SLIDER_TRACK_OFFSET)
        draw_slider(surface, pos, self.rect.w, self.frac, label, value_text)
