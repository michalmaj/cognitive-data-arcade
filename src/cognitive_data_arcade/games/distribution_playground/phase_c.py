# src/cognitive_data_arcade/games/distribution_playground/phase_c.py
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.chart import figure_to_surface, mpl_color, style_axes
from cognitive_data_arcade.engine.context_popup import ContextInfo, ContextPopup
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.distribution_playground.phase_a import _param_key
from cognitive_data_arcade.games.distribution_playground.simulator import (
    CompareResult,
    SimResult,
    compare,
    simulate,
)
from cognitive_data_arcade.games.distribution_playground.widgets import (
    ShapeTab,
    Slider,
    SliderSpec,
)
from cognitive_data_arcade.ui.lab_panel import (
    AREA_H,
    AREA_W,
    PAD,
    draw_card,
    draw_footer,
    draw_stat_row,
    fmt_minus,
    fmt_signed,
)

_CARD_Y = 16
_CARD_H = 292
_CARD_W = (AREA_W - 2 * PAD - 16) // 2
_CARD_A_X = PAD
_CARD_B_X = PAD + _CARD_W + 16
_CARD_PAD = 16
_SLIDER_W = _CARD_W - 2 * _CARD_PAD - 60  # leaves room for the value inside the card
_SLIDER_STEP = 50

_CHART_X = PAD
_CHART_Y = _CARD_Y + _CARD_H + 16
_CHART_W = 664
_CHART_H = 340
_STATS = pygame.Rect(
    _CHART_X + _CHART_W + 16, _CHART_Y, AREA_W - PAD - (_CHART_X + _CHART_W + 16), _CHART_H
)
_STATS_ROW_Y = _STATS.y + 16 + 26 + 4
_STATS_STEP = 40
_DPI = 100

_SLIDERS_BY_TYPE: dict[str, list[SliderSpec]] = {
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

_POPUP_STATS = {
    "delta": ContextInfo(
        "Różnica średnich",
        "Średnia B − średnia A",
        "Pokazuje przesunięcie, ale nie uwzględnia zmienności",
    ),
    "cohens_d": ContextInfo(
        "Cohen's d",
        "Standaryzowana różnica: (mu_A − mu_B) / sigma_pool. d > 0.8 to duży efekt",
        "Pozwala porównać efekt niezależnie od jednostki",
    ),
    "p_value": ContextInfo(
        "p-value (test Welcha)",
        "Prawdop. wyniku przy H0: mu_A=mu_B",
        "p < 0.05: odrzucamy H0, ale wynik zależy od N!",
    ),
    "sd_ratio": ContextInfo(
        "SD A / SD B",
        "Stosunek odchyleń standardowych obu prób",
        "Różnica zmienności między grupami",
    ),
}


class _ControlPanel:
    def __init__(self, x: int, y: int, w: int, h: int, name: str, bar: colors.RGB) -> None:
        self._x, self._y, self._w, self._h = x, y, w, h
        self._name = name
        self._bar = bar
        self._tabs = ShapeTab(x=x + _CARD_PAD, y=y + 46, w=w - 2 * _CARD_PAD)
        self._sliders: list[Slider] = []
        self._seed = 0
        self._build_sliders()

    @property
    def dist_type(self) -> str:
        return self._tabs.dist_type

    def get_params(self) -> dict[str, float]:
        specs = _SLIDERS_BY_TYPE[self._tabs.dist_type]
        return {_param_key(spec.label): float(sl.value) for spec, sl in zip(specs, self._sliders)}

    def simulate(self) -> SimResult:
        self._seed += 1
        return simulate(self._tabs.dist_type, self.get_params(), rng_seed=self._seed)

    def _build_sliders(self) -> None:
        specs = _SLIDERS_BY_TYPE[self._tabs.dist_type]
        self._sliders = [
            Slider(spec, x=self._x + _CARD_PAD, y=self._y + 94 + i * _SLIDER_STEP, w=_SLIDER_W)
            for i, spec in enumerate(specs)
        ]

    def handle_mousedown(self, pos: tuple[int, int]) -> bool:
        if self._tabs.handle_mousedown(pos):
            self._build_sliders()
            return True
        return any(sl.handle_mousedown(pos) for sl in self._sliders)

    def handle_mousemotion(self, pos: tuple[int, int], buttons: tuple) -> bool:
        changed = False
        for sl in self._sliders:
            if sl.handle_mousemotion(pos, buttons):
                changed = True
        return changed

    def draw(self, surface: pygame.Surface) -> None:
        rect = pygame.Rect(self._x, self._y, self._w, self._h)
        draw_card(surface, rect, self._name, self._bar)
        self._tabs.draw(surface)
        for sl in self._sliders:
            sl.draw(surface)


class PhaseCScene(Scene):
    def __init__(self) -> None:
        self._done = False
        self._panel_a = _ControlPanel(_CARD_A_X, _CARD_Y, _CARD_W, _CARD_H, "Rozkład A", colors.LAB)
        self._panel_b = _ControlPanel(
            _CARD_B_X, _CARD_Y, _CARD_W, _CARD_H, "Rozkład B", colors.ACCENT_LIGHT
        )
        self._popup = ContextPopup()
        self._result_a: SimResult | None = None
        self._result_b: SimResult | None = None
        self._compare: CompareResult | None = None
        self._chart_surf: pygame.Surface | None = None
        self._resimulate()
        self._register_stat_popups()

    def _resimulate(self) -> None:
        self._result_a = self._panel_a.simulate()
        self._result_b = self._panel_b.simulate()
        self._compare = compare(self._result_a, self._result_b)
        self._chart_surf = _render_overlay(self._result_a, self._result_b)

    def _register_stat_popups(self) -> None:
        self._popup.clear()
        for i, key in enumerate(["delta", "cohens_d", "p_value", "sd_ratio"]):
            rect = pygame.Rect(_STATS.x, _STATS_ROW_Y + i * _STATS_STEP - 8, _STATS.w, 34)
            self._popup.register(rect, _POPUP_STATS[key])

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._popup.handle_event(event):
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            changed_a = self._panel_a.handle_mousedown(event.pos)
            changed_b = self._panel_b.handle_mousedown(event.pos)
            if changed_a or changed_b:
                self._resimulate()
        elif event.type == pygame.MOUSEMOTION:
            changed_a = self._panel_a.handle_mousemotion(event.pos, event.buttons)
            changed_b = self._panel_b.handle_mousemotion(event.pos, event.buttons)
            if changed_a or changed_b:
                self._resimulate()

    def update(self, dt_ms: float) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def draw(self, surface: pygame.Surface, offset_y: int = 0) -> None:
        area = pygame.Surface((AREA_W, AREA_H))
        area.fill(colors.CANVAS)

        self._panel_a.draw(area)
        self._panel_b.draw(area)

        if self._chart_surf:
            area.blit(self._chart_surf, (_CHART_X, _CHART_Y))

        if self._compare:
            _draw_compare_stats(area, self._compare)
        draw_footer(area, AREA_W // 2, [((), "przeciągnij suwak"), ("PPM", "wyjaśnienie")])

        self._popup.draw(area)
        surface.blit(area, (0, offset_y))


def _draw_compare_stats(surface: pygame.Surface, c: CompareResult) -> None:
    draw_card(surface, _STATS, "Porównanie")
    rows = [
        ("Różnica średnich", fmt_signed(c.delta_mean, 1, " ms")),
        ("Cohen's d", fmt_minus(c.cohens_d)),
        ("p-value", f"{c.p_value:.3f}"),
        ("SD A / SD B", f"{c.sd_ratio:.2f}"),
    ]
    x, right = _STATS.x + 16, _STATS.right - 16
    for i, (label, value) in enumerate(rows):
        draw_stat_row(surface, x, right, _STATS_ROW_Y + i * _STATS_STEP, label, value)


def _render_overlay(a: SimResult, b: SimResult) -> pygame.Surface:
    fig, ax = plt.subplots(figsize=(_CHART_W / _DPI, _CHART_H / _DPI), dpi=_DPI, layout="tight")
    for result, color, label in ((a, colors.LAB, "A"), (b, colors.ACCENT_LIGHT, "B")):
        ax.hist(
            result.samples,
            bins="auto",
            density=True,
            color=mpl_color(color),
            alpha=0.55,
            edgecolor="none",
            label=label,
        )
    ax.legend(
        facecolor=mpl_color(colors.SURFACE),
        edgecolor=mpl_color(colors.LINE),
        labelcolor=mpl_color(colors.TEXT_2),
    )
    ax.set_xlabel("RT (ms)")
    style_axes(ax)
    return figure_to_surface(fig, (_CHART_W, _CHART_H))
