# src/cognitive_data_arcade/games/prediction_slider/phase_c.py
from __future__ import annotations

import numpy as np
import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.prediction_slider.simulator import fit_line
from cognitive_data_arcade.ui.lab_panel import (
    AREA_H,
    AREA_W,
    EYEBROW_GAP,
    PAD,
    ROW_H,
    draw_column,
    draw_footer,
    draw_stat_row,
    fmt_minus,
)
from cognitive_data_arcade.ui.widgets import draw_callout, draw_eyebrow

_LEFT_W = 300
_CANVAS = pygame.Rect(_LEFT_W + 16, 16, AREA_W - PAD - _LEFT_W - 16, AREA_H - 48 - 24)
_PAD = 32

_PLOT_LEFT = _CANVAS.x + _PAD
_PLOT_RIGHT = _CANVAS.right - _PAD
_PLOT_TOP = _CANVAS.y + _PAD
_PLOT_BOT = _CANVAS.bottom - _PAD

_X_MIN, _X_MAX = -0.5, 11.0
_Y_MIN, _Y_MAX = -1.0, 13.0
_GROUP_GAP = 20  # between two groups of rows in the panel
_POINT_R = 5
_OUTLIER_R = 10


def _d2p(xd: float, yd: float) -> tuple[int, int]:
    rx = (xd - _X_MIN) / (_X_MAX - _X_MIN)
    ry = (yd - _Y_MIN) / (_Y_MAX - _Y_MIN)
    px = _PLOT_LEFT + int(rx * (_PLOT_RIGHT - _PLOT_LEFT))
    py = _PLOT_BOT - int(ry * (_PLOT_BOT - _PLOT_TOP))
    return px, py


def _p2d(px: int, py: int) -> tuple[float, float]:
    rx = (px - _PLOT_LEFT) / max(1, _PLOT_RIGHT - _PLOT_LEFT)
    ry = (_PLOT_BOT - py) / max(1, _PLOT_BOT - _PLOT_TOP)
    return _X_MIN + rx * (_X_MAX - _X_MIN), _Y_MIN + ry * (_Y_MAX - _Y_MIN)


def _draw_dashed_line(surface, color, p0, p1, width=1, dash=10, gap=6):
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    length = max(1.0, (dx**2 + dy**2) ** 0.5)
    nx, ny = dx / length, dy / length
    d, drawing = 0.0, True
    while d < length:
        seg = min(dash if drawing else gap, length - d)
        if drawing:
            xa, ya = int(p0[0] + nx * d), int(p0[1] + ny * d)
            xb, yb = int(p0[0] + nx * (d + seg)), int(p0[1] + ny * (d + seg))
            pygame.draw.line(surface, color, (xa, ya), (xb, yb), width)
        d += seg
        drawing = not drawing


def _draw_regression_line(surface, slope, intercept, color, width, dashed=False):
    p0 = _d2p(_X_MIN, slope * _X_MIN + intercept)
    p1 = _d2p(_X_MAX, slope * _X_MAX + intercept)
    if dashed:
        _draw_dashed_line(surface, color, p0, p1, width)
    else:
        pygame.draw.line(surface, color, p0, p1, width)


class PhaseCScene(Scene):
    def __init__(self) -> None:
        self._done = False
        rng = np.random.default_rng(42)
        self._x_base = np.linspace(0.0, 10.0, 20)
        self._y_base = 0.8 * self._x_base + 2.0 + rng.normal(0, 0.5, 20)
        bs, bi, br2, _ = fit_line(self._x_base, self._y_base)
        self._base_slope = bs
        self._base_intercept = bi
        self._base_r2 = br2
        self._out_x = 5.0
        self._out_y = 6.0
        self._dragging = False
        self._show_baseline = True

    def _all_xy(self) -> tuple[np.ndarray, np.ndarray]:
        x = np.append(self._x_base, self._out_x)
        y = np.append(self._y_base, self._out_y)
        return x, y

    def _current_fit(self) -> tuple[float, float, float]:
        x, y = self._all_xy()
        slope, intercept, r2, _ = fit_line(x, y)
        return slope, intercept, r2

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            ox, oy = _d2p(self._out_x, self._out_y)
            px, py = event.pos
            if (px - ox) ** 2 + (py - oy) ** 2 <= 14**2:
                self._dragging = True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._dragging = False
        elif event.type == pygame.MOUSEMOTION and self._dragging:
            if not event.buttons[0]:
                # The release happened where this phase could not see it (in the phase
                # bar, or after a phase switch): the drag is over, the point stays put.
                self._dragging = False
                return
            xd, yd = _p2d(event.pos[0], event.pos[1])
            self._out_x = float(np.clip(xd, _X_MIN + 0.1, _X_MAX - 0.1))
            self._out_y = float(np.clip(yd, _Y_MIN + 0.1, _Y_MAX - 0.1))
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            self._show_baseline = not self._show_baseline

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        cur_slope, cur_intercept, cur_r2 = self._current_fit()
        self._draw_stats(surface, cur_slope, cur_r2)
        self._draw_canvas(surface, cur_slope, cur_intercept)
        draw_footer(
            surface,
            _CANVAS.centerx,
            [((), "przeciągnij czerwony punkt"), ("PPM", "linia bazowa")],
        )

    def _draw_rows(self, surface, y: int, rows) -> int:
        for label, value in rows:
            draw_stat_row(surface, PAD, _LEFT_W - PAD, y, label, value)
            y += ROW_H
        return y + _GROUP_GAP

    def _draw_group(self, surface, y: int, eyebrow: str, rows) -> int:
        draw_eyebrow(surface, (PAD, y), eyebrow)
        return self._draw_rows(surface, y + EYEBROW_GAP, rows)

    def _draw_stats(self, surface, cur_slope, cur_r2) -> None:
        y = draw_column(surface, pygame.Rect(0, 0, _LEFT_W, AREA_H), "Bez outlieru")
        y = self._draw_rows(
            surface,
            y,
            [("Slope", fmt_minus(self._base_slope, 3)), ("R²", f"{self._base_r2:.3f}")],
        )
        y = self._draw_group(
            surface,
            y,
            "Z outlierem",
            [("Slope", fmt_minus(cur_slope, 3)), ("R²", f"{cur_r2:.3f}")],
        )
        d_slope = abs(cur_slope - self._base_slope)
        y = self._draw_group(surface, y, "Wpływ outlieru", [("Zmiana slope", f"{d_slope:.3f}")])
        if self._out_x < 0.0 or self._out_x > 10.0:
            draw_callout(
                surface,
                pygame.Rect(PAD, y, _LEFT_W - 2 * PAD, 72),
                "Punkt poza zakresem danych — duża dźwignia!",
            )

    def _draw_canvas(self, surface, cur_slope, cur_intercept) -> None:
        pygame.draw.rect(surface, colors.SURFACE, _CANVAS, border_radius=8)
        for xv in range(0, 11, 2):
            pygame.draw.line(surface, colors.LINE, _d2p(xv, _Y_MIN), _d2p(xv, _Y_MAX), 1)
        for yv in range(0, 14, 2):
            pygame.draw.line(surface, colors.LINE, _d2p(_X_MIN, yv), _d2p(_X_MAX, yv), 1)
        surface.set_clip(_CANVAS)
        if self._show_baseline:
            _draw_regression_line(
                surface, self._base_slope, self._base_intercept, colors.TEXT_3, 2, dashed=True
            )
        _draw_regression_line(surface, cur_slope, cur_intercept, colors.PUZZLE, 2)
        surface.set_clip(None)
        for xv, yv in zip(self._x_base, self._y_base):
            pygame.draw.circle(surface, colors.ACCENT_LIGHT, _d2p(xv, yv), _POINT_R)
        ox, oy = _d2p(self._out_x, self._out_y)
        pygame.draw.circle(surface, colors.ERROR, (ox, oy), _OUTLIER_R)
        pygame.draw.circle(surface, colors.TEXT, (ox, oy), _OUTLIER_R, 2)

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return None
