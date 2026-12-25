# src/cognitive_data_arcade/games/eda/ui_results.py
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.chart import figure_to_surface, mpl_color, style_axes
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.games.eda.simulator import SimResult
from cognitive_data_arcade.ui.widgets import draw_eyebrow

_CHART_W, _CHART_H = 480, 240
_DPI = 100
_BINS = 20
# Two conditions in two categorical tokens; outliers in PUZZLE (a warning).
_C1 = mpl_color(colors.ACCENT_LIGHT)
_C2 = mpl_color(colors.LAB)
_OUT = mpl_color(colors.PUZZLE)
_COL1_X = 130  # first value column, from the panel's x
_COL2_X = 270
_RESULTS_W = 620


def _interpret(r: SimResult) -> list[tuple[str, colors.RGB]]:
    n = len(r.cond1)
    pooled_sd = (r.sd1 + r.sd2) / 2.0
    d = abs(r.observed_diff) / pooled_sd if pooled_sd > 0 else 0.0
    lines: list[tuple[str, colors.RGB]] = []

    if r.p_value < 0.05:
        lines.append((f"Różnica istotna stat. (p={r.p_value:.3f} < 0.05).", colors.DONE))
    else:
        lines.append((f"Brak istotności stat. (p={r.p_value:.3f} ≥ 0.05).", colors.ERROR))

    if d < 0.2:
        lines.append((f"Efekt znikomy (d={d:.2f}) — zbyt mały do wykrycia.", colors.ERROR))
    elif d < 0.5:
        lines.append((f"Efekt mały (d={d:.2f}). Potrzeba dużej próby.", colors.TEXT_2))
    elif d < 0.8:
        lines.append((f"Efekt średni (d={d:.2f}) — wykrywalny przy N ~ 30.", colors.PUZZLE))
    else:
        lines.append((f"Efekt duży (d={d:.2f}) — łatwy do wykrycia.", colors.DONE))

    if r.p_value >= 0.05 and d >= 0.3:
        needed = min(200, round(16.0 / (d * d)))
        if needed > n:
            lines.append((f"Potrzebujesz ~{needed} os./warunek, masz {n}.", colors.PUZZLE))

    impact = max(abs(r.mean1 - r.mean1_no_out), abs(r.mean2 - r.mean2_no_out))
    if impact > 20:
        lines.append((f"Outliery przesunęły średnią o {impact:.0f} ms — uwaga!", colors.PUZZLE))
    elif impact > 5:
        lines.append((f"Outliery: mały wpływ na średnią ({impact:.0f} ms).", colors.TEXT_2))

    return lines


class ChartPanel:
    def __init__(self) -> None:
        self._surface: pygame.Surface | None = None

    def update(self, result: SimResult) -> None:
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(_CHART_W / _DPI, _CHART_H / _DPI), dpi=_DPI)
        _data = [
            (
                ax1,
                result.cond1,
                result.outlier_mask1,
                _C1,
                "Warunek 1 (baseline)",
                result.mean1,
                result.mean1_no_out,
            ),
            (
                ax2,
                result.cond2,
                result.outlier_mask2,
                _C2,
                "Warunek 2 (+efekt)",
                result.mean2,
                result.mean2_no_out,
            ),
        ]
        for ax, cond, mask, color, title, mean_all, mean_clean in _data:
            # Shared bins: outlier bars as wide as the rest, not a sub-pixel sliver.
            edges = np.histogram_bin_edges(cond, bins=_BINS)
            ax.hist(cond[~mask], bins=edges, color=color, alpha=0.85)
            if mask.any():
                ax.hist(cond[mask], bins=edges, color=_OUT, alpha=0.9)
            ax.axvline(mean_all, color=mpl_color(colors.TEXT), linewidth=1.5, linestyle="-")
            if abs(mean_all - mean_clean) > 2:
                ax.axvline(
                    mean_clean, color=mpl_color(colors.TEXT_3), linewidth=1.2, linestyle="--"
                )
            ax.set_title(title, fontsize=9)
            ax.set_xlabel("RT (ms)", fontsize=8)
            ax.tick_params(labelsize=7)
            style_axes(ax)
        plt.tight_layout(pad=1.2)
        self._surface = figure_to_surface(fig, (_CHART_W, _CHART_H))

    def draw(self, surface: pygame.Surface, x: int, y: int) -> None:
        if self._surface is None:
            text = "Kliknij „Generuj”, aby wygenerować dane"
            msg = get_font_px(15).render(text, True, colors.TEXT_3)
            surface.blit(msg, (x + 10, y + _CHART_H // 2))
            return
        surface.blit(self._surface, (x, y))


class ResultsPanel:
    def __init__(self) -> None:
        self._result: SimResult | None = None
        self._threshold: int | None = None

    def update(self, result: SimResult, threshold: int | None) -> None:
        self._result = result
        self._threshold = threshold

    def draw(self, surface: pygame.Surface, x: int, y: int) -> None:
        if self._result is None:
            return
        r = self._result
        label_font = get_font_px(13)
        value_font = get_font_px(15)

        draw_eyebrow(surface, (x + _COL1_X, y), "Warunek 1")
        draw_eyebrow(surface, (x + _COL2_X, y), "Warunek 2")
        rows = [
            ("średnia", f"{r.mean1:.1f} ms", f"{r.mean2:.1f} ms"),
            ("SD", f"{r.sd1:.1f} ms", f"{r.sd2:.1f} ms"),
            ("bez outlierów", f"{r.mean1_no_out:.1f} ms", f"{r.mean2_no_out:.1f} ms"),
        ]
        row_y = y + 22
        for label, v1, v2 in rows:
            lbl = label_font.render(label, True, colors.TEXT_3)
            surface.blit(lbl, (x, row_y + 2))
            surface.blit(value_font.render(v1, True, colors.TEXT), (x + _COL1_X, row_y))
            surface.blit(value_font.render(v2, True, colors.TEXT), (x + _COL2_X, row_y))
            row_y += 22

        dy = row_y + 12 - y

        def blit(text: str, color: colors.RGB, font: pygame.font.Font, gap: int = 4) -> None:
            nonlocal dy
            surface.blit(font.render(text, True, color), (x, y + dy))
            dy += font.get_linesize() + gap

        diff = f"Obserwowana różnica: {r.observed_diff:+.1f} ms"
        blit(diff, colors.TEXT, get_font_px(16, "semibold"))
        blit(f"t = {r.t_stat:.2f} · p = {r.p_value:.3f}", colors.TEXT_3, label_font)

        if self._threshold is not None:
            confirmed = r.observed_diff >= self._threshold
            verdict = "potwierdzona" if confirmed else "obalona"
            sign = "≥" if confirmed else "<"
            text = (
                f"Hipoteza ≥ {self._threshold} ms → {verdict}"
                f" ({r.observed_diff:.0f} {sign} {self._threshold})"
            )
            blit(text, colors.DONE if confirmed else colors.ERROR, value_font)

        dy += 10
        pygame.draw.line(surface, colors.LINE, (x, y + dy), (x + _RESULTS_W, y + dy))
        dy += 12
        draw_eyebrow(surface, (x, y + dy), "Interpretacja")
        dy += 22
        interp_font = get_font_px(14)
        for text, color in _interpret(r):
            blit(text, color, interp_font)
