# src/cognitive_data_arcade/games/distribution_playground/phase_a.py
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.chart import figure_to_surface, mpl_color, style_axes
from cognitive_data_arcade.engine.context_popup import ContextInfo, ContextPopup
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.distribution_playground.simulator import (
    SimResult,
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
    ROW_H,
    draw_column,
    draw_footer,
    draw_stat_row,
    fmt_minus,
)
from cognitive_data_arcade.ui.widgets import draw_eyebrow

_LEFT_W = 388  # the parameter column
_SLIDER_X = PAD
_SLIDER_W = 280  # leaves room for the value inside the column
_SLIDER_Y0 = 64
_SLIDER_STEP = 60
_STATS_Y = 320

_CHART_X = _LEFT_W + PAD
_CHART_Y = 64
_CHART_W = AREA_W - _CHART_X - PAD
_CHART_H = 580
_TABS_Y = 16
_DPI = 100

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

_POPUP_CONTENT: dict[str, ContextInfo] = {
    "mu": ContextInfo(
        "Średnia (mu)",
        "Centrum rozkładu. mu = suma(x) / N",
        "Przesuwa cały rozkład w lewo lub w prawo",
    ),
    "sigma": ContextInfo(
        "Odch. std (sigma)",
        "Przeciętne odchylenie od średniej.",
        "Większe sigma → szerszy, niższy rozkład",
    ),
    "tau": ContextInfo(
        "Ogon exp. (tau)",
        "Średnia składowej wykładniczej w Ex-Gaussian",
        "Większe tau → dłuższy ogon prawostronny",
    ),
    "N": ContextInfo(
        "Próbka (N)", "Liczba losowanych obserwacji", "Większe N → bardziej stabilny histogram"
    ),
    "min": ContextInfo(
        "Minimum", "Dolna granica rozkładu jednostajnego", "Przesuwa lewy kraniec rozkładu"
    ),
    "max": ContextInfo(
        "Maksimum", "Górna granica rozkładu jednostajnego", "Przesuwa prawy kraniec rozkładu"
    ),
    "mean": ContextInfo("Średnia próbkowa", "x_sr = suma(x_i) / N", "Czuła na outliery"),
    "median": ContextInfo(
        "Mediana", "Wartość środkowa po posortowaniu próbki", "Odporna na outliery"
    ),
    "sd": ContextInfo(
        "Odchylenie std.",
        "Przeciętne odchylenie obserwacji od średniej",
        "Większe SD = szerszy rozkład",
    ),
    "iqr": ContextInfo(
        "IQR", "Q3 − Q1: środkowe 50% danych", "Odporny na outliery miernik rozrzutu"
    ),
    "skew": ContextInfo(
        "Skośność",
        "Miara asymetrii. 0=symetryczny, >0=ogon w prawo",
        "RT-y mają skośność >0 (prawy ogon)",
    ),
}


def _param_key(label: str) -> str:
    lo = label.lower()
    if "minimum" in lo or lo.startswith("min"):
        return "min"
    if "maksimum" in lo or lo.startswith("maks"):
        return "max"
    if "mu" in lo or "srednia" in lo or "średnia" in lo:
        return "mu"
    if "sigma" in lo or "odch" in lo:
        return "sigma"
    if "tau" in lo or "ogon" in lo:
        return "tau"
    return "N"


class PhaseAScene(Scene):
    def __init__(self) -> None:
        self._done = False
        self._tabs = ShapeTab(x=_CHART_X, y=_TABS_Y, w=_CHART_W)
        self._sliders: list[Slider] = []
        self._result: SimResult | None = None
        self._chart_surf: pygame.Surface | None = None
        self._popup = ContextPopup()
        self._seed = 0
        self._build_sliders()
        self._resimulate()

    def _build_sliders(self) -> None:
        dist = self._tabs.dist_type
        specs = _SLIDERS[dist]
        self._sliders = [
            Slider(spec, x=_SLIDER_X, y=_SLIDER_Y0 + i * _SLIDER_STEP, w=_SLIDER_W)
            for i, spec in enumerate(specs)
        ]
        self._register_slider_popups()

    def _register_slider_popups(self) -> None:
        self._popup.clear()
        dist = self._tabs.dist_type
        if dist == "normal":
            keys = ["mu", "sigma", "N"]
        elif dist == "uniform":
            keys = ["min", "max", "N"]
        else:
            keys = ["mu", "sigma", "tau", "N"]
        for slider, key in zip(self._sliders, keys):
            self._popup.register(slider.rect, _POPUP_CONTENT[key])
        for i, key in enumerate(_STAT_KEYS):
            row = pygame.Rect(PAD, _STATS_Y + 26 + i * ROW_H - 4, _LEFT_W - 2 * PAD, ROW_H)
            self._popup.register(row, _POPUP_CONTENT[key])

    def _get_params(self) -> dict[str, float]:
        dist = self._tabs.dist_type
        specs = _SLIDERS[dist]
        return {_param_key(spec.label): float(sl.value) for spec, sl in zip(specs, self._sliders)}

    def _resimulate(self) -> None:
        self._result = simulate(self._tabs.dist_type, self._get_params(), rng_seed=self._seed)
        self._seed += 1
        self._chart_surf = _render_chart(self._result)

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._popup.handle_event(event):
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._tabs.handle_mousedown(event.pos):
                self._build_sliders()
                self._resimulate()
                return
            changed = False
            for sl in self._sliders:
                if sl.handle_mousedown(event.pos):
                    changed = True
            if changed:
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
        draw_column(area, pygame.Rect(0, 0, _LEFT_W, AREA_H), "Parametry")
        for sl in self._sliders:
            sl.draw(area)
        if self._result:
            _draw_stats(area, self._result, y=_STATS_Y)

        self._tabs.draw(area)
        if self._chart_surf:
            area.blit(self._chart_surf, (_CHART_X, _CHART_Y))
        draw_footer(
            area,
            _CHART_X + _CHART_W // 2,
            [((), "przeciągnij suwak"), ("PPM", "wyjaśnienie")],
        )

        self._popup.draw(area)
        surface.blit(area, (0, offset_y))


_STAT_KEYS = ("mean", "median", "sd", "iqr", "skew")


def _draw_stats(surface: pygame.Surface, r: SimResult, y: int) -> None:
    draw_eyebrow(surface, (PAD, y), "Statystyki próbki")
    stats = [
        ("Średnia", f"{r.mean:.1f} ms"),
        ("Mediana", f"{r.median:.1f} ms"),
        ("SD", f"{r.sd:.1f} ms"),
        ("IQR", f"{r.iqr:.1f} ms"),
        ("Skośność", fmt_minus(r.skewness)),
    ]
    for i, (label, value) in enumerate(stats):
        draw_stat_row(surface, PAD, _LEFT_W - PAD, y + 26 + i * ROW_H, label, value)


def _render_chart(r: SimResult) -> pygame.Surface:
    fig, ax = plt.subplots(figsize=(_CHART_W / _DPI, _CHART_H / _DPI), dpi=_DPI, layout="tight")
    ax.hist(
        r.samples,
        bins="auto",
        density=True,
        color=mpl_color(colors.ACCENT_LIGHT),
        alpha=0.85,
        edgecolor="none",
    )
    ax.set_xlabel("RT (ms)")
    ax.set_ylabel("Gęstość")
    style_axes(ax)
    return figure_to_surface(fig, (_CHART_W, _CHART_H))
