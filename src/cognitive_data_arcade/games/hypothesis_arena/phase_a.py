# src/cognitive_data_arcade/games/hypothesis_arena/phase_a.py
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pygame
from scipy import stats as sp_stats

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.chart import figure_to_surface, mpl_color, style_axes
from cognitive_data_arcade.engine.context_popup import ContextInfo, ContextPopup
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.hypothesis_arena.simulator import (
    TwoGroupResult,
    compute_power,
    generate_two_groups,
    strength_label,
)
from cognitive_data_arcade.games.hypothesis_arena.widgets import _AlphaButtons, _FloatSlider
from cognitive_data_arcade.ui.lab_panel import (
    AREA_H,
    AREA_W,
    PAD,
    ROW_H,
    draw_column,
    draw_footer,
    draw_scrollbar,
    draw_stat_row,
    fmt_minus,
    scroll_thumb,
)
from cognitive_data_arcade.ui.widgets import draw_callout, draw_eyebrow

_LEFT_W = 340
_SLIDER_W = 240
_ALPHA_Y = 184
_STATS_Y = 264
_CALLOUT_Y = 404
_VIEW_H = AREA_H - 48  # the chart column's window; the footer row stays clear
_CHART_X = _LEFT_W + 16
_SCROLLBAR_W = 6
_SCROLL_TRACK = pygame.Rect(AREA_W - 16 - _SCROLLBAR_W, 8, _SCROLLBAR_W, _VIEW_H - 16)
_CHART_W = _SCROLL_TRACK.x - 10 - _CHART_X
_SCROLL_H = 920
_DPI = 100
_N_SIM = 1000

_POPUPS_A: dict[str, ContextInfo] = {
    "slider_n": ContextInfo(
        title="N na grupę",
        body="Liczba uczestników w każdej z dwóch grup. Większe N → mniejszy błąd standardowy → łatwiej wykryć efekt.",
        impact="Przesuń N do 300 przy d = 0.10 — p spadnie poniżej 0.05 mimo trywialnego efektu!",
    ),
    "slider_d": ContextInfo(
        title="Cohen's d — prawdziwy rozmiar efektu",
        body="d = różnica średnich / odchylenie pooled. Skala: < 0.10 pomijalny, 0.10–0.30 mały, 0.30–0.50 średni, 0.50–0.80 duży.",
        impact="d = 0.10 to efekt realny, ale w praktyce bez znaczenia klinicznego.",
    ),
    "alpha_btn": ContextInfo(
        title="Poziom istotności alfa",
        body="Prawdopodobieństwo błędu I rodzaju — odrzucenia H0, gdy jest prawdziwa. alfa = 0.05 to konwencja, nie prawo natury.",
        impact="alfa = 0.01 zmniejsza fałszywe alarmy, ale zwiększa przeoczenia (błąd II rodzaju).",
    ),
    "chart_curves": ContextInfo(
        title="Rozkłady populacji — wizualizacja efektu",
        body="Fioletowa krzywa to kontrola, turkusowa to interwencja. Strzałka d pokazuje odległość między średnimi w jednostkach SD.",
        impact="Małe d oznacza duże nakładanie się rozkładów — ciężko odróżnić grupy.",
    ),
    "chart_dots": ContextInfo(
        title="Próba — dane z bieżącego eksperymentu",
        body="Losowa próba o zadanym N z populacji o zadanym d. Każde odświeżenie losuje nową próbę.",
        impact="Przy małym N wyniki są bardzo zmienne — p zmienia się drastycznie między próbami.",
    ),
    "chart_hist": ContextInfo(
        title="Histogram p-value z 1000 symulacji",
        body="Dystrybucja p-value po 1000 niezależnych eksperymentach o tym samym N i d. Wyróżnione słupki to p < alfa.",
        impact="Przy d = 0 histogram powinien być jednostajny (każde p równie prawdopodobne).",
    ),
    "stats_block": ContextInfo(
        title="Blok statystyk",
        body="t-stat: obserwowana statystyka testowa. Moc: prawdopodobieństwo wykrycia efektu o tym d przy tym N i alfa.",
        impact="Moc < 50% oznacza, że badanie jest za słabe — częściej przeoczysz efekt, niż go wykryjesz.",
    ),
}


def _gauss(x: float, mu: float, sigma: float) -> float:
    return float(np.exp(-0.5 * ((x - mu) / sigma) ** 2) / (sigma * np.sqrt(2 * np.pi)))


def _legend(ax) -> None:
    ax.legend(
        facecolor=mpl_color(colors.SURFACE),
        edgecolor=mpl_color(colors.LINE),
        labelcolor=mpl_color(colors.TEXT_2),
    )


class PhaseAScene(Scene):
    def __init__(self) -> None:
        self._done = False
        w = _SLIDER_W
        self._sl_n = _FloatSlider("N na grupę", 10, 500, 50, 10, PAD, 64, w, fmt=".0f")
        self._sl_d = _FloatSlider("Cohen's d (prawdziwy)", 0.0, 1.0, 0.50, 0.05, PAD, 124, w)
        self._alpha_btn = _AlphaButtons(PAD, _ALPHA_Y)
        self._result: TwoGroupResult | None = None
        self._chart_surf: pygame.Surface | None = None
        self._scroll_y = 0
        self._popup = ContextPopup()
        self._register_popups()
        self._regenerate()

    def _max_scroll(self) -> int:
        return max(0, _SCROLL_H - _VIEW_H)

    def _scrollbar_rect(self) -> pygame.Rect | None:
        """The scrollbar thumb in phase coordinates, or None when the column fits."""
        return scroll_thumb(_SCROLL_TRACK, _VIEW_H, _SCROLL_H, self._scroll_y)

    def _register_popups(self) -> None:
        self._popup.clear()
        self._popup.register(self._sl_n.rect, _POPUPS_A["slider_n"])
        self._popup.register(self._sl_d.rect, _POPUPS_A["slider_d"])
        self._popup.register(self._alpha_btn.rect, _POPUPS_A["alpha_btn"])
        stats_rect = pygame.Rect(PAD, _STATS_Y + 22, _LEFT_W - 2 * PAD, 4 * ROW_H)
        self._popup.register(stats_rect, _POPUPS_A["stats_block"])
        sy = self._scroll_y
        chart_h_each = _SCROLL_H // 3
        for i, key in enumerate(["chart_curves", "chart_dots", "chart_hist"]):
            top = i * chart_h_each - sy
            rect = pygame.Rect(_CHART_X, top, _CHART_W, chart_h_each).clip(
                pygame.Rect(_CHART_X, 0, _CHART_W, _VIEW_H)
            )
            if rect.h > 0:
                self._popup.register(rect, _POPUPS_A[key])

    def _regenerate(self) -> None:
        n = int(self._sl_n.value)
        d = self._sl_d.value
        self._result = generate_two_groups(n=n, true_d=d, seed=None)
        self._chart_surf = self._render_charts(n, d)

    def _render_charts(self, n: int, d: float) -> pygame.Surface:
        alpha = self._alpha_btn.value
        ctrl, treat = mpl_color(colors.ACCENT_LIGHT), mpl_color(colors.LAB)
        text = mpl_color(colors.TEXT)
        fig = plt.figure(figsize=(_CHART_W / _DPI, _SCROLL_H / _DPI), dpi=_DPI, layout="tight")
        axs = fig.subplots(3, 1)

        # Chart 1: overlapping normal curves
        ax1 = axs[0]
        xs = np.linspace(-4, 4 + d, 400)
        ax1.fill_between(
            xs, 0, [_gauss(x, 0, 1) for x in xs], alpha=0.35, color=ctrl, label="Kontrola"
        )
        ax1.fill_between(
            xs, 0, [_gauss(x, d, 1) for x in xs], alpha=0.35, color=treat, label="Interwencja"
        )
        ax1.axvline(0, color=ctrl, lw=1, ls="--")
        ax1.axvline(d, color=treat, lw=1, ls="--")
        ax1.set_ylim(0, 0.52)  # headroom so the d arrow sits inside the axes
        if abs(d) > 0.01:
            mid_y = 0.44
            ax1.annotate(
                "",
                xy=(d, mid_y),
                xytext=(0, mid_y),
                arrowprops=dict(arrowstyle="<->", color=text, lw=1.2),
            )
            ax1.text(d / 2, mid_y + 0.02, f"d = {d:.2f}", ha="center", color=text)
        _legend(ax1)
        ax1.set_title("Rozkłady populacji")
        style_axes(ax1)

        # Chart 2: dot plot of sample
        ax2 = axs[1]
        if self._result is not None:
            rng = np.random.default_rng(7)
            jit = rng.uniform(-0.15, 0.15, n)
            ax2.scatter(jit, self._result.x_ctrl, s=12, alpha=0.7, color=ctrl)
            ax2.scatter(jit + 1.0, self._result.x_treat, s=12, alpha=0.7, color=treat)
            ax2.hlines(self._result.x_ctrl.mean(), -0.25, 0.25, colors=ctrl, lw=2)
            ax2.hlines(self._result.x_treat.mean(), 0.75, 1.25, colors=treat, lw=2)
            ax2.set_xticks([0, 1])
            ax2.set_xticklabels([f"Kontrola\nN = {n}", f"Interwencja\nN = {n}"])
        ax2.set_title("Dane z bieżącej próby")
        style_axes(ax2)

        # Chart 3: p-value histogram
        ax3 = axs[2]
        rng2 = np.random.default_rng(99)
        p_vals = []
        for _ in range(_N_SIM):
            c = rng2.standard_normal(n)
            t_ = rng2.standard_normal(n) + d
            _, pv = sp_stats.ttest_ind(c, t_)
            p_vals.append(pv)
        p_arr = np.array(p_vals)
        bins = np.linspace(0, 1, 11)
        counts, _ = np.histogram(p_arr, bins=bins)
        bar_colors = [ctrl if b < alpha else mpl_color(colors.TEXT_3) for b in bins[:-1]]
        ax3.bar(
            bins[:-1],
            counts,
            width=0.1,
            align="edge",
            color=bar_colors,
            edgecolor=mpl_color(colors.SURFACE),
            lw=0.5,
        )
        ax3.axvline(alpha, color=mpl_color(colors.TEXT_3), lw=1.5, ls="--")
        pct = 100 * (p_arr < alpha).mean()
        ax3.text(
            0.98,
            0.92,
            f"{pct:.0f}% istotnych (p < alfa = {alpha:g})",
            transform=ax3.transAxes,
            ha="right",
            color=text,
        )
        ax3.set_xlabel("p-value")
        ax3.set_title("Histogram p-value (1000 symulacji)")
        style_axes(ax3)

        return figure_to_surface(fig, (_CHART_W, _SCROLL_H))

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._popup.handle_event(event):
            return
        changed = False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for sl in [self._sl_n, self._sl_d]:
                if sl.handle_mousedown(event.pos):
                    changed = True
        elif event.type == pygame.MOUSEMOTION:
            for sl in [self._sl_n, self._sl_d]:
                if sl.handle_mousemotion(event.pos, event.buttons):
                    changed = True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._sl_n._dragging = False
            self._sl_d._dragging = False
        elif event.type == pygame.MOUSEWHEEL:
            old = self._scroll_y
            self._scroll_y = max(0, min(self._scroll_y - event.y * 30, self._max_scroll()))
            if self._scroll_y != old:
                self._register_popups()
        if self._alpha_btn.handle_event(event):
            changed = True
        if changed:
            self._regenerate()
            self._register_popups()

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_column(surface, pygame.Rect(0, 0, _LEFT_W, AREA_H), "Parametry")
        self._sl_n.draw(surface)
        self._sl_d.draw(surface)
        self._alpha_btn.draw(surface)
        if self._result is not None:
            self._draw_stats(surface)

        if self._chart_surf is not None:
            surface.set_clip(pygame.Rect(_LEFT_W, 0, AREA_W - _LEFT_W, _VIEW_H))
            surface.blit(self._chart_surf, (_CHART_X, -self._scroll_y))
            surface.set_clip(None)
        draw_scrollbar(surface, _SCROLL_TRACK, _VIEW_H, _SCROLL_H, self._scroll_y)
        items = [((), "przeciągnij suwak"), ("PPM", "wyjaśnienie")]
        if self._max_scroll() > 0:
            items.insert(0, ((), "kółko myszy — przewiń wykresy"))
        draw_footer(surface, (_LEFT_W + AREA_W) // 2, items)
        self._popup.draw(surface)

    def _draw_stats(self, surface: pygame.Surface) -> None:
        r = self._result
        alpha = self._alpha_btn.value
        power = compute_power(int(self._sl_n.value), self._sl_d.value, alpha)
        draw_eyebrow(surface, (PAD, _STATS_Y), "Statystyki")
        rows = [
            ("p-value", f"{r.p_value:.4f}"),
            ("Cohen's d", f"{fmt_minus(r.cohens_d, 3)} ({strength_label(r.cohens_d)})"),
            ("t-stat", fmt_minus(r.t_stat, 3)),
            ("Moc testu", f"{power * 100:.0f}%"),
        ]
        y = _STATS_Y + 26
        for label, value in rows:
            draw_stat_row(surface, PAD, _LEFT_W - PAD, y, label, value)
            y += ROW_H

        # trap warning
        if r.p_value < alpha and abs(r.cohens_d) < 0.20:
            draw_callout(
                surface,
                pygame.Rect(PAD, _CALLOUT_Y, _LEFT_W - 2 * PAD, 96),
                f"Pułapka! p = {r.p_value:.3f}, ale d = {fmt_minus(r.cohens_d)} — efekt "
                "trywialny. Istotne statystycznie nie znaczy ważne klinicznie.",
            )

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> None:
        return None
