# src/cognitive_data_arcade/games/prediction_slider/phase_b.py
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.chart import figure_to_surface, mpl_color, style_axes
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.prediction_slider.simulator import (
    _SCENARIOS,
    Scenario,
    fit_line,
    predict,
    simulate_scenario,
)
from cognitive_data_arcade.games.prediction_slider.widgets import _VerticalSlider
from cognitive_data_arcade.ui.lab_panel import AREA_H, AREA_W, PAD, draw_card, draw_stat_row
from cognitive_data_arcade.ui.widgets import (
    BUTTON_H,
    button_size,
    draw_button,
    draw_key_hints,
    draw_mark,
)

_SCENARIO_CARD = pygame.Rect(PAD, 16, AREA_W - 2 * PAD, 76)
_ACTION_Y = AREA_H - 12 - BUTTON_H  # the button row under the chart
_ACTION_CY = _ACTION_Y + BUTTON_H // 2
_CHART_RECT = pygame.Rect(
    PAD, _SCENARIO_CARD.bottom + 12, AREA_W - 2 * PAD, _ACTION_Y - 12 - _SCENARIO_CARD.bottom - 12
)
_DPI = 100
# The R² label sits on a SURFACE box so points under it do not cut through the text.
_LABEL_BOX = {
    "facecolor": mpl_color(colors.SURFACE),
    "edgecolor": mpl_color(colors.LINE),
    "boxstyle": "round,pad=0.3",
}
_TITLE_PX = 20
_MARK = 20
_CONFIRM = "Zatwierdź predykcję"
_HINT = "przeciągnij suwaki, potem kliknij Zatwierdź predykcję"

# The axes box inside the chart, in pixels; fixed (not "tight") so the sliders drawn over
# the chart line up with its data coordinates.
_AX_L, _AX_R, _AX_T, _AX_B = 64, 16, 16, 56
_AX_LEFT = _CHART_RECT.x + _AX_L
_AX_RIGHT = _CHART_RECT.right - _AX_R
_AX_TOP = _CHART_RECT.y + _AX_T
_AX_BOT = _CHART_RECT.bottom - _AX_B
_MARGIN = 0.05  # axis padding around the scenario's data range

_N_SLIDERS = 5


def _xlim(sc: Scenario) -> tuple[float, float]:
    pad = _MARGIN * (sc.x_max - sc.x_min)
    return sc.x_min - pad, sc.x_max + pad


def _ylim(sc: Scenario) -> tuple[float, float]:
    pad = _MARGIN * (sc.y_max - sc.y_min)
    return sc.y_min - pad, sc.y_max + pad


def _x_data_to_px(x_data: float, sc: Scenario) -> int:
    lo, hi = _xlim(sc)
    return _AX_LEFT + round((x_data - lo) / (hi - lo) * (_AX_RIGHT - _AX_LEFT))


def _y_data_to_px(y_data: float, sc: Scenario) -> int:
    lo, hi = _ylim(sc)
    return _AX_BOT - round((y_data - lo) / (hi - lo) * (_AX_BOT - _AX_TOP))


class PhaseBScene(Scene):
    def __init__(self) -> None:
        self._done = False
        self._scenario_idx = 0
        self._state = "waiting"  # "waiting" | "revealed"
        self._score = 0
        self._round_score = 0
        self._x_data: np.ndarray | None = None
        self._y_data: np.ndarray | None = None
        self._x_pts: np.ndarray | None = None
        self._sliders: list[_VerticalSlider] = []
        self._scatter_surf: pygame.Surface | None = None
        self._load_scenario()

    @property
    def _scenario(self) -> Scenario:
        return _SCENARIOS[self._scenario_idx]

    def _load_scenario(self) -> None:
        sc = self._scenario
        self._x_data, self._y_data = simulate_scenario(sc)
        self._x_pts = np.linspace(
            sc.x_min + 0.1 * (sc.x_max - sc.x_min),
            sc.x_max - 0.1 * (sc.x_max - sc.x_min),
            _N_SLIDERS,
        )
        self._sliders = [
            _VerticalSlider(
                x_px=_x_data_to_px(xp, sc),
                y_top_px=_y_data_to_px(sc.y_max, sc),
                y_bot_px=_y_data_to_px(sc.y_min, sc),
                y_min=sc.y_min,
                y_max=sc.y_max,
            )
            for xp in self._x_pts
        ]
        self._scatter_surf = self._render_scatter(show_regression=False)
        self._state = "waiting"

    def _render_scatter(
        self,
        show_regression: bool = False,
        predictions: list[float] | None = None,
    ) -> pygame.Surface:
        sc = self._scenario
        w, h = _CHART_RECT.size
        fig, ax = plt.subplots(figsize=(w / _DPI, h / _DPI), dpi=_DPI)
        fig.subplots_adjust(
            left=_AX_L / w, right=1 - _AX_R / w, bottom=_AX_B / h, top=1 - _AX_T / h
        )
        ax.scatter(
            self._x_data, self._y_data, s=18, alpha=0.75, color=mpl_color(colors.ACCENT_LIGHT)
        )
        ax.set_xlim(*_xlim(sc))
        ax.set_ylim(*_ylim(sc))

        for xp in self._x_pts:
            ax.axvline(xp, color=mpl_color(colors.TEXT_3), ls="--", lw=1.2)

        if show_regression and self._x_data is not None:
            slope, intercept, r2, _ = fit_line(self._x_data, self._y_data)
            x_line = np.linspace(sc.x_min, sc.x_max, 100)
            ax.plot(
                x_line, slope * x_line + intercept, color=mpl_color(colors.PUZZLE), lw=2, zorder=4
            )
            ax.text(
                0.98,
                0.97,
                f"R² = {r2:.3f}",
                transform=ax.transAxes,
                ha="right",
                va="top",
                color=mpl_color(colors.TEXT),
                bbox=_LABEL_BOX,
            )
            if predictions is not None:
                y_range = sc.y_max - sc.y_min
                for xp, pred in zip(self._x_pts, predictions):
                    y_true = predict(xp, slope, intercept)
                    close = abs(pred - y_true) / y_range <= 0.15
                    col = mpl_color(colors.DONE if close else colors.ERROR)
                    ax.plot([xp, xp], [pred, y_true], color=col, lw=2, zorder=5)
                    ax.scatter([xp], [pred], s=70, color=col, zorder=6, marker="^")

        ax.set_xlabel(sc.x_label_pl)
        ax.set_ylabel(sc.y_label_pl)
        style_axes(ax)
        return figure_to_surface(fig, (w, h))

    def _compute_score(self) -> int:
        sc = self._scenario
        slope, intercept, _, _ = fit_line(self._x_data, self._y_data)
        errors = [
            abs(sl.value - predict(xp, slope, intercept))
            for xp, sl in zip(self._x_pts, self._sliders)
        ]
        mae = float(np.mean(errors))
        y_range = sc.y_max - sc.y_min
        normalized_mae = mae / y_range
        return max(0, int(100 - normalized_mae * 200))

    def _confirm(self) -> None:
        predictions = [sl.value for sl in self._sliders]
        self._scatter_surf = self._render_scatter(show_regression=True, predictions=predictions)
        self._round_score = self._compute_score()
        self._score += self._round_score
        self._state = "revealed"

    def _next_scenario(self) -> None:
        if self._scenario_idx < len(_SCENARIOS) - 1:
            self._scenario_idx += 1
            self._load_scenario()
        else:
            self._scenario_idx = 0
            self._score = 0
            self._load_scenario()

    def _action_label(self) -> str:
        if self._state == "waiting":
            return _CONFIRM
        is_last = self._scenario_idx == len(_SCENARIOS) - 1
        return "Graj ponownie" if is_last else "Następny scenariusz"

    def _action_rect(self) -> pygame.Rect:
        """The row's one button: confirm while predicting, then the next scenario."""
        w, h = button_size(self._action_label())
        return pygame.Rect(AREA_W - PAD - w, _ACTION_Y, w, h)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if self._action_rect().collidepoint(pos):
                if self._state == "waiting":
                    self._confirm()
                else:
                    self._next_scenario()
                return
            if self._state == "waiting":
                for sl in self._sliders:
                    if sl.handle_mousedown(pos):
                        break
        elif event.type == pygame.MOUSEMOTION:
            for sl in self._sliders:
                sl.handle_mousemotion(event.pos, event.buttons)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            for sl in self._sliders:
                sl._dragging = False

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        self._draw_scenario_card(surface)
        if self._scatter_surf:
            surface.blit(self._scatter_surf, _CHART_RECT.topleft)
        action = self._action_rect()
        draw_button(surface, action.topleft, self._action_label(), "primary")
        if self._state == "waiting":
            for sl in self._sliders:
                sl.draw(surface)
            draw_key_hints(surface, ((PAD + action.x - 16) // 2, _ACTION_CY), [((), _HINT)])
        else:
            self._draw_verdict(surface)

    def _draw_scenario_card(self, surface: pygame.Surface) -> None:
        card = _SCENARIO_CARD
        y = draw_card(surface, card, f"Scenariusz {self._scenario_idx + 1} / {len(_SCENARIOS)}")
        title = get_font_px(_TITLE_PX, "semibold").render(
            self._scenario.title_pl, True, colors.TEXT
        )
        surface.blit(title, (card.x + 16, y - 4))
        right = card.right - 16
        draw_stat_row(surface, right - 140, right, card.y + 14, "Wynik", str(self._score))

    def _round_color(self) -> tuple[int, int, int]:
        if self._round_score >= 70:
            return colors.DONE
        return colors.PUZZLE if self._round_score >= 40 else colors.ERROR

    def _draw_verdict(self, surface: pygame.Surface) -> None:
        color = self._round_color()
        mark = pygame.Rect(PAD, _ACTION_CY - _MARK // 2, _MARK, _MARK)
        draw_mark(surface, mark, color == colors.DONE)
        text = get_font_px(17, "medium").render(
            f"Wynik rundy: {self._round_score} / 100", True, color
        )
        surface.blit(text, (mark.right + 10, _ACTION_CY - text.get_height() // 2))

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return None
