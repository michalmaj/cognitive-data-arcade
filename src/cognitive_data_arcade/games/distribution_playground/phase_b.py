# src/cognitive_data_arcade/games/distribution_playground/phase_b.py
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.chart import figure_to_surface, mpl_color, style_axes
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.distribution_playground.phase_a import _param_key
from cognitive_data_arcade.games.distribution_playground.simulator import (
    SimResult,
    match_score,
    random_target,
    simulate,
)
from cognitive_data_arcade.games.distribution_playground.widgets import (
    SHAPE_NAMES,
    ShapeTab,
    Slider,
    SliderSpec,
)
from cognitive_data_arcade.ui.lab_panel import (
    AREA_H,
    AREA_W,
    PAD,
    ROW_H,
    draw_column,
    draw_footer,
    draw_key_value,
    draw_stat_row,
)
from cognitive_data_arcade.ui.widgets import (
    BUTTON_H,
    button_size,
    draw_button,
    draw_eyebrow,
    draw_mark,
)

_LEFT_W = 388
_SLIDER_X = PAD
_SLIDER_W = 280
_SLIDER_Y0 = 64
_SLIDER_STEP = 60
_SCORE_Y = 320

_CHART_X = _LEFT_W + PAD
_CHART_Y = 64
_CHART_W = AREA_W - _CHART_X - PAD
_CHART_H = 520
_TABS_Y = 16
_BUTTONS_Y = _CHART_Y + _CHART_H + 16
_BUTTON_GAP = 10
_DPI = 100
_MAX_HINTS = 3
_SUCCESS_THRESHOLD = 85.0
_BUTTON_LABELS = ("Wskazówka", "Poddaj się", "Nowy cel")
_MARK = 18

_SLIDERS: dict[str, list[SliderSpec]] = {
    "normal": [
        SliderSpec("Średnia (mu) ms", 200, 800, 400, 10),
        SliderSpec("Odch. std (sigma) ms", 20, 200, 80, 10),
        SliderSpec("Próbka (N)", 20, 200, 50, 10),
    ],
    "uniform": [
        SliderSpec("Minimum ms", 100, 600, 300, 10),
        SliderSpec("Maksimum ms", 300, 1000, 600, 10),
        SliderSpec("Próbka (N)", 20, 200, 50, 10),
    ],
    "exgaussian": [
        SliderSpec("Średnia (mu) ms", 200, 600, 350, 10),
        SliderSpec("Odch. std (sigma) ms", 20, 150, 60, 10),
        SliderSpec("Ogon exp. (tau) ms", 20, 300, 100, 10),
        SliderSpec("Próbka (N)", 20, 200, 50, 10),
    ],
}


class PhaseBScene(Scene):
    def __init__(self) -> None:
        self._done = False
        import numpy as np

        self._rng = np.random.default_rng(None)
        self._tabs = ShapeTab(x=_CHART_X, y=_TABS_Y, w=_CHART_W)
        self._sliders: list[Slider] = []
        self._hints_used = 0
        self._revealed = False
        self._success = False
        self._target: SimResult | None = None
        self._chart_surf: pygame.Surface | None = None
        self._student_result: SimResult | None = None
        self._seed = 0
        self._build_sliders()
        self.new_target()

    def hints_used(self) -> int:
        return self._hints_used

    def target_revealed(self) -> bool:
        return self._revealed

    def use_hint(self) -> None:
        if self._hints_used < _MAX_HINTS:
            self._hints_used += 1

    def give_up(self) -> None:
        self._revealed = True

    def new_target(self) -> None:
        self._target = random_target(self._rng)
        self._hints_used = 0
        self._revealed = False
        self._success = False
        self._resimulate()

    def _build_sliders(self) -> None:
        specs = _SLIDERS[self._tabs.dist_type]
        self._sliders = [
            Slider(spec, x=_SLIDER_X, y=_SLIDER_Y0 + i * _SLIDER_STEP, w=_SLIDER_W)
            for i, spec in enumerate(specs)
        ]

    def _get_params(self) -> dict[str, float]:
        dist = self._tabs.dist_type
        specs = _SLIDERS[dist]
        return {_param_key(spec.label): float(sl.value) for spec, sl in zip(specs, self._sliders)}

    def _resimulate(self) -> None:
        self._student_result = simulate(
            self._tabs.dist_type, self._get_params(), rng_seed=self._seed
        )
        self._seed += 1
        self._chart_surf = _render_chart(self._target, self._student_result)
        if self._target:
            self._success = self._score() >= _SUCCESS_THRESHOLD

    def _score(self) -> float:
        if self._target is None:
            return 0.0
        return match_score(
            self._tabs.dist_type,
            self._get_params(),
            self._target.dist_type,
            self._target.params,
        )

    def _button_rects(self) -> list[pygame.Rect]:
        rects: list[pygame.Rect] = []
        x = _CHART_X
        for label in _BUTTON_LABELS:
            w, _ = button_size(label)
            rects.append(pygame.Rect(x, _BUTTONS_Y, w, BUTTON_H))
            x += w + _BUTTON_GAP
        return rects

    def handle_event(self, event: pygame.event.Event) -> None:
        hint_rect, give_up_rect, new_rect = self._button_rects()

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if hint_rect.collidepoint(event.pos):
                self.use_hint()
                return
            if give_up_rect.collidepoint(event.pos):
                self.give_up()
                return
            if new_rect.collidepoint(event.pos):
                self.new_target()
                return
            if self._tabs.handle_mousedown(event.pos):
                self._build_sliders()
                self._resimulate()
                return
            for sl in self._sliders:
                if sl.handle_mousedown(event.pos):
                    self._resimulate()
        elif event.type == pygame.MOUSEMOTION:
            changed = False
            for sl in self._sliders:
                if sl.handle_mousemotion(event.pos, event.buttons):
                    changed = True
            if changed:
                self._resimulate()

    def update(self, dt_ms: float) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def draw(self, surface: pygame.Surface, offset_y: int = 0) -> None:
        area = pygame.Surface((AREA_W, AREA_H))
        area.fill(colors.CANVAS)
        draw_column(area, pygame.Rect(0, 0, _LEFT_W, AREA_H), "Twoje parametry")
        for sl in self._sliders:
            sl.draw(area)
        self._draw_score(area)

        self._tabs.draw(area)
        if self._chart_surf:
            area.blit(self._chart_surf, (_CHART_X, _CHART_Y))
        enabled = (self._hints_used < _MAX_HINTS, not self._revealed, True)
        for i, (rect, label) in enumerate(zip(self._button_rects(), _BUTTON_LABELS)):
            kind = "primary" if i == 2 else ("secondary" if enabled[i] else "disabled")
            draw_button(area, rect.topleft, label, kind)
        draw_footer(area, _CHART_X + _CHART_W // 2, [((), "przeciągnij suwak")])
        surface.blit(area, (0, offset_y))

    def _draw_score(self, area: pygame.Surface) -> None:
        right = _LEFT_W - PAD
        y = _SCORE_Y
        draw_eyebrow(area, (PAD, y), "Dopasowanie")
        if self._target:
            color = colors.DONE if self._success else colors.TEXT
            value = draw_key_value(area, (PAD, y + 22), f"{self._score():.0f}%", color)
            if self._success:
                mark = pygame.Rect(value.right + 14, value.centery - _MARK // 2, _MARK, _MARK)
                draw_mark(area, mark, True)
                text = get_font_px(15, "medium").render("Świetnie! Dalej →", True, colors.DONE)
                area.blit(text, (mark.right + 8, value.centery - text.get_height() // 2))
        y += 72
        draw_stat_row(area, PAD, right, y, "Wskazówki", f"{self._hints_used} / {_MAX_HINTS}")
        y += ROW_H
        if self._hints_used >= 1 and self._target:
            shape = SHAPE_NAMES.get(self._target.dist_type, self._target.dist_type)
            draw_stat_row(area, PAD, right, y, "Typ rozkładu", shape)
            y += ROW_H
        if self._revealed and self._target:
            y += 12
            draw_eyebrow(area, (PAD, y), "Cel")
            y += 26
            for key, value in self._target.params.items():
                draw_stat_row(area, PAD, right, y, key, f"{value:.0f}")
                y += ROW_H


def _render_chart(target: SimResult | None, student: SimResult | None) -> pygame.Surface:
    """The target's histogram in TEXT_3 under the student's in ACCENT_LIGHT."""
    fig, ax = plt.subplots(figsize=(_CHART_W / _DPI, _CHART_H / _DPI), dpi=_DPI, layout="tight")
    if target is not None:
        ax.hist(
            target.samples,
            bins="auto",
            density=True,
            color=mpl_color(colors.TEXT_3),
            alpha=0.55,
            edgecolor="none",
            label="Cel",
        )
    if student is not None:
        ax.hist(
            student.samples,
            bins="auto",
            density=True,
            color=mpl_color(colors.ACCENT_LIGHT),
            alpha=0.6,
            edgecolor="none",
            label="Twój rozkład",
        )
    ax.set_xlabel("RT (ms)")
    ax.set_ylabel("Gęstość")
    legend = ax.legend(
        facecolor=mpl_color(colors.SURFACE),
        edgecolor=mpl_color(colors.LINE),
        labelcolor=mpl_color(colors.TEXT_2),
    )
    legend.set_frame_on(True)
    style_axes(ax)
    return figure_to_surface(fig, (_CHART_W, _CHART_H))
