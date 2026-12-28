# src/cognitive_data_arcade/games/prediction_slider/phase_a.py
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.chart import figure_to_surface, mpl_color, style_axes
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.prediction_slider.simulator import fit_line, simulate_data
from cognitive_data_arcade.games.prediction_slider.widgets import _FloatSlider
from cognitive_data_arcade.ui.lab_panel import (
    AREA_H,
    AREA_W,
    PAD,
    ROW_H,
    draw_column,
    draw_footer,
    draw_stat_row,
    fmt_minus,
)
from cognitive_data_arcade.ui.widgets import draw_eyebrow

_LEFT_W = 340
_SLIDER_W = 240
_STATS_Y = 264
_CHART_X = _LEFT_W + 16
_CHART_Y = 16
_CHART_W = AREA_W - PAD - _CHART_X
_CHART_H = AREA_H - 48 - _CHART_Y - 8
_DPI = 100
# The R² label sits on a SURFACE box so points under it do not cut through the text.
_LABEL_BOX = {
    "facecolor": mpl_color(colors.SURFACE),
    "edgecolor": mpl_color(colors.LINE),
    "boxstyle": "round,pad=0.3",
}


class PhaseAScene(Scene):
    def __init__(self) -> None:
        self._done = False
        w = _SLIDER_W
        self._sl_n = _FloatSlider("N (rozmiar próby)", 10, 300, 50, 5, PAD, 64, w, fmt=".0f")
        self._sl_sigma = _FloatSlider("Szum (sigma)", 0.1, 3.0, 1.0, 0.1, PAD, 124, w)
        self._sl_slope = _FloatSlider("Nachylenie (slope)", -2.0, 2.0, 1.0, 0.1, PAD, 184, w)
        self._chart_surf: pygame.Surface | None = None
        self._fitted_slope = 0.0
        self._fitted_intercept = 0.0
        self._r2 = 0.0
        self._rmse = 0.0
        self._regenerate()

    def _regenerate(self) -> None:
        n = int(self._sl_n.value)
        sigma = self._sl_sigma.value
        slope = self._sl_slope.value
        x, y = simulate_data(n=n, slope=slope, intercept=2.0, noise=sigma, seed=None)
        fs, fi, r2, residuals = fit_line(x, y)
        self._fitted_slope = fs
        self._fitted_intercept = fi
        self._r2 = r2
        self._rmse = float(np.sqrt(np.mean(residuals**2)))
        self._chart_surf = self._render_chart(x, y, fs, fi, r2, residuals)

    def _render_chart(self, x, y, fs, fi, r2, residuals) -> pygame.Surface:
        points, fit = mpl_color(colors.ACCENT_LIGHT), mpl_color(colors.PUZZLE)
        fig, (ax1, ax2) = plt.subplots(
            2,
            1,
            figsize=(_CHART_W / _DPI, _CHART_H / _DPI),
            dpi=_DPI,
            height_ratios=[0.6, 0.4],
            layout="tight",
        )
        ax1.scatter(x, y, s=18, alpha=0.75, color=points)
        x_line = np.linspace(x.min(), x.max(), 100)
        ax1.plot(x_line, fs * x_line + fi, color=fit, lw=2)
        ax1.text(
            0.97,
            0.95,
            f"R² = {r2:.3f}",
            transform=ax1.transAxes,
            ha="right",
            va="top",
            color=mpl_color(colors.TEXT),
            bbox=_LABEL_BOX,
        )
        ax1.set_title("Dane i linia regresji")
        style_axes(ax1)

        y_hat = fs * x + fi
        ax2.scatter(y_hat, residuals, s=14, alpha=0.75, color=mpl_color(colors.LAB))
        ax2.axhline(0, color=mpl_color(colors.TEXT_3), lw=1.5, ls="--")
        ax2.set_xlabel("Wartości dopasowane")
        ax2.set_ylabel("Reszty")
        ax2.set_title("Wykres reszt")
        style_axes(ax2)

        return figure_to_surface(fig, (_CHART_W, _CHART_H))

    def handle_event(self, event: pygame.event.Event) -> None:
        changed = False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for sl in [self._sl_n, self._sl_sigma, self._sl_slope]:
                if sl.handle_mousedown(event.pos):
                    changed = True
        elif event.type == pygame.MOUSEMOTION:
            for sl in [self._sl_n, self._sl_sigma, self._sl_slope]:
                if sl.handle_mousemotion(event.pos, event.buttons):
                    changed = True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            for sl in [self._sl_n, self._sl_sigma, self._sl_slope]:
                sl._dragging = False
        if changed:
            self._regenerate()

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_column(surface, pygame.Rect(0, 0, _LEFT_W, AREA_H), "Parametry")
        self._sl_n.draw(surface)
        self._sl_sigma.draw(surface)
        self._sl_slope.draw(surface)
        self._draw_stats(surface)
        if self._chart_surf is not None:
            surface.blit(self._chart_surf, (_CHART_X, _CHART_Y))
        draw_footer(surface, (_LEFT_W + AREA_W) // 2, [((), "przeciągnij suwak")])

    def _draw_stats(self, surface: pygame.Surface) -> None:
        draw_eyebrow(surface, (PAD, _STATS_Y), "Dopasowanie")
        rows = [
            ("R²", f"{self._r2:.3f}"),
            ("Slope (fitted)", fmt_minus(self._fitted_slope, 3)),
            ("Intercept", fmt_minus(self._fitted_intercept, 3)),
            ("RMSE", f"{self._rmse:.3f}"),
        ]
        y = _STATS_Y + 26
        for label, value in rows:
            draw_stat_row(surface, PAD, _LEFT_W - PAD, y, label, value)
            y += ROW_H

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return None
