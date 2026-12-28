from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.chart import figure_to_surface, mpl_color, style_axes
from cognitive_data_arcade.engine.context_popup import ContextInfo, ContextPopup
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.correlation_trap.simulator import (
    CorrResult,
    generate_correlated,
)
from cognitive_data_arcade.ui.lab_panel import (
    AREA_H,
    AREA_W,
    PAD,
    ROW_H,
    draw_column,
    draw_footer,
    draw_stat_row,
    fmt_signed,
)
from cognitive_data_arcade.ui.widgets import SLIDER_TRACK_OFFSET, draw_eyebrow, draw_slider

_LEFT_W = 388
_SLIDER_W = 280
_SLIDER_Y0 = 64
_SLIDER_STEP = 60
_STATS_Y = 264

_CHART_X = _LEFT_W + PAD
_CHART_Y = 16
_CHART_W = AREA_W - _CHART_X - PAD
_CHART_H = 560
_SCALE_Y = _CHART_Y + _CHART_H + 16  # the scale's eyebrow
_SCALE_CELL_Y = _SCALE_Y + 22
_SCALE_H = 32
_SCALE_GAP = 4
_SCALE_PX = 13
_DPI = 100
_MINUS = "−"

_POPUPS_A: dict[str, ContextInfo] = {
    "slider_r": ContextInfo(
        title="Korelacja Pearsona (r)",
        body=(
            "r mierzy liniowy związek między zmiennymi. Zakres: −1 do +1.\n"
            "r = 0 to brak związku liniowego."
        ),
        impact="Wyższe |r| → punkty bliżej linii trendu.",
    ),
    "slider_n": ContextInfo(
        title="Liczba obserwacji (N)",
        body=(
            "Większe N → stabilniejsze szacunki r.\nPrzy małym N nawet duże r może być przypadkowe."
        ),
        impact="N < 30 to za mało, by ufać r bez testu istotności.",
    ),
    "slider_noise": ContextInfo(
        title="Szum (noise)",
        body=(
            "Dodatkowy rozrzut Y niezależny od r strukturalnego.\n"
            "Wizualnie chmura wygląda mniej 'liniowo'."
        ),
        impact="Duży szum przy r = 0.8 pokazuje, że wizualna ocena może mylić.",
    ),
    "scatter": ContextInfo(
        title="Wykres punktowy (scatterplot)",
        body=(
            "Każda kropka to jedna obserwacja (X, Y).\n"
            "Kształt chmury: liniowy, krzywoliniowy lub brak związku."
        ),
        impact="Zawsze patrz na wykres przed podaniem r!",
    ),
    "stat_r": ContextInfo(
        title="r Pearsona — co to znaczy?",
        body=(
            "r = cov(X,Y) / (sigma_X * sigma_Y). Zakłada liniowość.\n"
            "Nieliniowe zależności dają r ~ 0 mimo wzorca."
        ),
        impact="Zawsze wykreślaj dane — samo r nie wystarcza!",
    ),
    "stat_r2": ContextInfo(
        title="R² — współczynnik determinacji",
        body=(
            "R² = r² mówi, jaki % wariancji Y wyjaśnia X.\nR² = 0.49 → X wyjaśnia 49% wariancji Y."
        ),
        impact="Pozostałe 1 − R² to wariancja niewyjaśniona modelem.",
    ),
    "strength_scale": ContextInfo(
        title="Siła korelacji — skala werbalna",
        body=(
            "|r| < 0.3 słaba; 0.3–0.5 umiarkowana;\n"
            "0.5–0.7 silna; > 0.7 bardzo silna. Wartości umowne!"
        ),
        impact="W psychologii r = 0.3 bywa ważne mimo „słabej” etykiety.",
    ),
}

_SCALE_LABELS = ("silna −", "umiarkowana −", "słaba", "umiarkowana +", "silna +")


def _scale_rects() -> list[pygame.Rect]:
    """The five strength-scale cells under the chart, in phase coordinates."""
    w = (_CHART_W - _SCALE_GAP * (len(_SCALE_LABELS) - 1)) // len(_SCALE_LABELS)
    return [
        pygame.Rect(_CHART_X + i * (w + _SCALE_GAP), _SCALE_CELL_Y, w, _SCALE_H)
        for i in range(len(_SCALE_LABELS))
    ]


def _scale_index(r: float) -> int:
    """The lit cell, on the same cut-offs as ``strength_label`` (0.3 / 0.5)."""
    a = abs(r)
    if a < 0.30:
        return 2  # centre: none or weak
    if a < 0.50:
        return 3 if r >= 0 else 1  # moderate
    return 4 if r >= 0 else 0  # strong / very strong


def display_strength(label: str) -> str:
    """The simulator's strength label with a typographic minus ("silna -" → "silna −")."""
    return label.replace("-", _MINUS)


class _FloatSlider:
    """Minimal float-value slider for Phase A."""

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


class PhaseAScene(Scene):
    def __init__(self) -> None:
        self._done = False
        x0, w, y0, step = PAD, _SLIDER_W, _SLIDER_Y0, _SLIDER_STEP
        self._sl_r = _FloatSlider("Korelacja (r)", -1.0, 1.0, 0.50, 0.01, x0, y0, w)
        self._sl_n = _FloatSlider("Próbka (N)", 20, 500, 150, 10, x0, y0 + step, w, fmt=".0f")
        self._sl_noise = _FloatSlider("Szum (noise)", 0.0, 1.0, 0.00, 0.05, x0, y0 + 2 * step, w)
        self._sliders = [self._sl_r, self._sl_n, self._sl_noise]
        self._result: CorrResult | None = None
        self._chart_surf: pygame.Surface | None = None
        self._popup = ContextPopup()
        self._register_popups()
        self._regenerate()

    def _register_popups(self) -> None:
        self._popup.clear()
        scatter_rect = pygame.Rect(_CHART_X, _CHART_Y, _CHART_W, _CHART_H)
        stat_r_rect = pygame.Rect(PAD, _STATS_Y + 26 - 4, _LEFT_W - 2 * PAD, ROW_H)
        stat_r2_rect = stat_r_rect.move(0, ROW_H)
        cells = _scale_rects()
        scale_rect = cells[0].union(cells[-1])
        self._popup.register(self._sl_r.rect, _POPUPS_A["slider_r"])
        self._popup.register(self._sl_n.rect, _POPUPS_A["slider_n"])
        self._popup.register(self._sl_noise.rect, _POPUPS_A["slider_noise"])
        self._popup.register(scatter_rect, _POPUPS_A["scatter"])
        self._popup.register(stat_r_rect, _POPUPS_A["stat_r"])
        self._popup.register(stat_r2_rect, _POPUPS_A["stat_r2"])
        self._popup.register(scale_rect, _POPUPS_A["strength_scale"])

    def _regenerate(self) -> None:
        r = self._sl_r.value
        n = int(self._sl_n.value)
        noise = self._sl_noise.value
        seed = n * 7 + 42
        self._result = generate_correlated(r, noise, n, seed=seed)
        self._chart_surf = _render_chart(self._result)

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._popup.handle_event(event):
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            results = [sl.handle_mousedown(event.pos) for sl in self._sliders]
            changed = any(results)
            if changed:
                self._regenerate()
        elif event.type == pygame.MOUSEMOTION:
            results = [sl.handle_mousemotion(event.pos, event.buttons) for sl in self._sliders]
            changed = any(results)
            if changed:
                self._regenerate()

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
            _draw_stats(area, self._result)
            _draw_scale(area, self._result.r)
        if self._chart_surf:
            area.blit(self._chart_surf, (_CHART_X, _CHART_Y))
        draw_footer(
            area,
            _CHART_X + _CHART_W // 2,
            [((), "przeciągnij suwak"), ("PPM", "wyjaśnienie")],
        )
        self._popup.draw(area)
        surface.blit(area, (0, offset_y))


def _draw_stats(surface: pygame.Surface, result: CorrResult) -> None:
    draw_eyebrow(surface, (PAD, _STATS_Y), "Statystyki")
    stats = [
        ("r Pearsona", fmt_signed(result.r, 3)),
        ("R²", f"{result.r2:.3f}"),
        ("Siła", display_strength(result.strength)),
        ("N obserwacji", str(len(result.x))),
    ]
    for i, (label, value) in enumerate(stats):
        draw_stat_row(surface, PAD, _LEFT_W - PAD, _STATS_Y + 26 + i * ROW_H, label, value)


def _draw_scale(surface: pygame.Surface, r: float) -> None:
    draw_eyebrow(surface, (_CHART_X, _SCALE_Y), "Siła korelacji")
    current = _scale_index(r)
    font = get_font_px(_SCALE_PX)
    for i, (rect, label) in enumerate(zip(_scale_rects(), _SCALE_LABELS)):
        on = i == current
        pygame.draw.rect(
            surface, colors.ACCENT_BG if on else colors.SURFACE_2, rect, border_radius=6
        )
        if on:
            pygame.draw.rect(surface, colors.ACCENT_LIGHT, rect, 1, border_radius=6)
        text = font.render(label, True, colors.TEXT if on else colors.TEXT_2)
        surface.blit(text, text.get_rect(center=rect.center))


def _render_chart(result: CorrResult) -> pygame.Surface:
    fig, ax = plt.subplots(figsize=(_CHART_W / _DPI, _CHART_H / _DPI), dpi=_DPI, layout="tight")
    ax.scatter(result.x, result.y, color=mpl_color(colors.ACCENT_LIGHT), alpha=0.7, s=20)
    m = float(result.r * result.y.std() / max(1e-9, result.x.std()))
    b = float(result.y.mean() - m * result.x.mean())
    x_line = [float(result.x.min()), float(result.x.max())]
    y_line = [m * xv + b for xv in x_line]
    ax.plot(x_line, y_line, color=mpl_color(colors.TEXT_3), linestyle="--")
    ax.text(
        0.98,
        0.98,
        f"r = {fmt_signed(result.r, 3)}",
        transform=ax.transAxes,
        color=mpl_color(colors.TEXT),
        va="top",
        ha="right",
    )
    ax.set_title("Wykres punktowy — X i Y")
    ax.set_xticks([])
    ax.set_yticks([])
    style_axes(ax)
    return figure_to_surface(fig, (_CHART_W, _CHART_H))
