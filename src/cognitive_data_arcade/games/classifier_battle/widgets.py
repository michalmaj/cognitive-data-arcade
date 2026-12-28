from __future__ import annotations

import numpy as np
import pygame

from cognitive_data_arcade.engine import colors

_DOT_RADIUS = 6
_INSET = _DOT_RADIUS + 8  # keeps every point whole inside the card
_CARD_RADIUS = 12
_LINE_W = 3
_CROSS_HALF = 4

# Class 0 warm, class 1 cool, as before the restyle; told apart by colour-blind students too.
CLASS_COLORS: tuple[colors.RGB, colors.RGB] = (colors.PUZZLE, colors.LAB)


def inset_rect(rect: pygame.Rect) -> pygame.Rect:
    """The area of *rect* the data's [0, 1] square is drawn in."""
    return rect.inflate(-2 * _INSET, -2 * _INSET)


def draw_cross(surface: pygame.Surface, center: tuple[int, int], half: int, width: int) -> None:
    """A TEXT cross: a misclassified point."""
    cx, cy = center
    pygame.draw.line(surface, colors.TEXT, (cx - half, cy - half), (cx + half, cy + half), width)
    pygame.draw.line(surface, colors.TEXT, (cx - half, cy + half), (cx + half, cy - half), width)


def draw_points(
    surface: pygame.Surface,
    plot: pygame.Rect,
    X: np.ndarray,
    y: np.ndarray,
    misclassified: np.ndarray | None = None,
) -> None:
    """The data points in *plot*, misclassified ones crossed."""
    for i, (px, py) in enumerate(X):
        center = (round(plot.x + px * plot.w), round(plot.y + py * plot.h))
        pygame.draw.circle(surface, CLASS_COLORS[int(y[i])], center, _DOT_RADIUS)
        if misclassified is not None and misclassified[i]:
            draw_cross(surface, center, _CROSS_HALF, 2)


def draw_line(surface: pygame.Surface, points: list[tuple[int, int]]) -> None:
    """The student's boundary, in TEXT."""
    if len(points) >= 2:
        pygame.draw.lines(surface, colors.TEXT, False, points, _LINE_W)


class DrawCanvas:
    """Freehand decision boundary drawn over a 2D scatter plot."""

    def __init__(self, rect: pygame.Rect) -> None:
        self.rect = rect
        self.plot_rect = inset_rect(rect)
        self._X: np.ndarray = np.empty((0, 2))
        self._y: np.ndarray = np.empty(0, dtype=int)
        self._polyline: list[tuple[int, int]] = []
        self._drawing = False

    def load_data(self, X: np.ndarray, y: np.ndarray) -> None:
        """X in [0,1]^2, y binary labels 0/1."""
        self._X = X
        self._y = y
        self._polyline = []
        self._drawing = False

    def _clamp(self, pos: tuple[int, int]) -> tuple[int, int]:
        """*pos* held inside the plot, so the line never leaves the card."""
        r = self.plot_rect
        return (min(max(pos[0], r.left), r.right), min(max(pos[1], r.top), r.bottom))

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self._polyline = [self._clamp(event.pos)]
                self._drawing = True
        elif event.type == pygame.MOUSEMOTION and self._drawing and event.buttons[0]:
            self._polyline.append(self._clamp(event.pos))
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._drawing = False

    def clear(self) -> None:
        self._polyline = []
        self._drawing = False

    @property
    def polyline(self) -> list[tuple[int, int]]:
        """Polyline in screen pixel coordinates."""
        return self._polyline

    @property
    def polyline_normalised(self) -> list[tuple[float, float]]:
        """Polyline in the data's [0,1] space: relative to the area the points are drawn in."""
        r = self.plot_rect
        return [((x - r.x) / r.w, (y - r.y) / r.h) for x, y in self._polyline]

    def is_valid(self) -> bool:
        """True when polyline vertical span >= 60% of the plot's height."""
        if len(self._polyline) < 2:
            return False
        ys = [p[1] for p in self._polyline]
        return (max(ys) - min(ys)) >= 0.6 * self.plot_rect.h

    def draw(
        self,
        surface: pygame.Surface,
        *,
        misclassified: np.ndarray | None = None,
    ) -> None:
        """Draw the card, the data points and the polyline onto surface."""
        pygame.draw.rect(surface, colors.SURFACE, self.rect, border_radius=_CARD_RADIUS)
        pygame.draw.rect(surface, colors.LINE, self.rect, 1, border_radius=_CARD_RADIUS)
        draw_points(surface, self.plot_rect, self._X, self._y, misclassified)
        draw_line(surface, self._polyline)
