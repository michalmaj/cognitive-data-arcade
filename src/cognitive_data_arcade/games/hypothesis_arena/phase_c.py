# src/cognitive_data_arcade/games/hypothesis_arena/phase_c.py
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.chart import figure_to_surface, mpl_color, style_axes
from cognitive_data_arcade.engine.context_popup import ContextInfo, ContextPopup
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.hypothesis_arena.simulator import compute_power, min_n_for_power
from cognitive_data_arcade.games.hypothesis_arena.widgets import _AlphaButtons, _FloatSlider
from cognitive_data_arcade.ui.lab_panel import (
    AREA_H,
    AREA_W,
    PAD,
    ROW_H,
    draw_column,
    draw_footer,
    draw_stat_row,
)
from cognitive_data_arcade.ui.widgets import draw_callout, draw_eyebrow

_LEFT_W = 300
_SLIDER_W = 208
_ALPHA_Y = 184
_ROWS_Y = 264
_CALLOUT_Y = 414
_RIGHT_X = _LEFT_W + 16
_RIGHT_W = AREA_W - PAD - _RIGHT_X
_ROW_LABEL_W = 96
_CELL_GAP = 8
_CELL_W = (_RIGHT_W - _ROW_LABEL_W - _CELL_GAP) // 2
_CELL_H = 112
_CELL_Y0 = 64
_CELL_BAR_H = 4
_CURVE_Y = _CELL_Y0 + 2 * _CELL_H + _CELL_GAP + 16
_CURVE_H = AREA_H - 48 - 8 - _CURVE_Y
_DPI = 100
_MINUS = "−"


def _cell_rects() -> list[pygame.Rect]:
    """The error-matrix cells: Błąd I, Moc, Poprawna decyzja, Błąd II (phase coordinates)."""
    xs = (_RIGHT_X + _ROW_LABEL_W, _RIGHT_X + _ROW_LABEL_W + _CELL_W + _CELL_GAP)
    ys = (_CELL_Y0, _CELL_Y0 + _CELL_H + _CELL_GAP)
    return [
        pygame.Rect(xs[c], ys[r], _CELL_W, _CELL_H) for c, r in ((0, 0), (1, 0), (0, 1), (1, 1))
    ]


_POPUPS_C: dict[str, ContextInfo] = {
    "cell_type1": ContextInfo(
        title="Błąd I rodzaju (fałszywy alarm)",
        body="Odrzucasz H0, gdy H0 jest prawdziwa. Prawdopodobieństwo = alfa. Np. ogłaszasz, że lek działa, choć nie działa.",
        impact="Zmniejsz alfa (0.01), żeby rzadziej alarmować fałszywie — ale zwiększysz beta.",
    ),
    "cell_power": ContextInfo(
        title="Moc testu (trafne wykrycie)",
        body="Odrzucasz H0, gdy H0 jest fałszywa. Prawdopodobieństwo = 1 − beta. Im większe N lub d, tym lepsza moc.",
        impact="Moc < 80% to za małe badanie. Moc 90% i więcej to solidna nauka.",
    ),
    "cell_type2": ContextInfo(
        title="Błąd II rodzaju (przeoczony efekt)",
        body="Nie odrzucasz H0, gdy H0 jest fałszywa. Prawdopodobieństwo = beta. Np. lek działa, ale badanie tego nie wykazało.",
        impact="Zmniejsz beta zwiększając N lub wybierając większe d do wykrycia.",
    ),
    "cell_correct": ContextInfo(
        title="Poprawna decyzja (brak efektu — OK)",
        body="Nie odrzucasz H0, gdy H0 jest prawdziwa. Prawdopodobieństwo = 1 − alfa. Poprawna decyzja bez efektu.",
        impact="To dobry wynik — brak fałszywego alarmu, gdy naprawdę nie ma efektu.",
    ),
    "power_curve": ContextInfo(
        title="Krzywa mocy",
        body="Pokazuje, jak rośnie moc testu wraz z N przy ustalonym d i alfa. Cel: moc ≥ 80% (przerywana linia).",
        impact="Żółty marker to Twoje aktualne N. Przesuwaj suwak N wzdłuż krzywej.",
    ),
}


class PhaseCScene(Scene):
    def __init__(self) -> None:
        self._done = False
        x0, w = PAD, _SLIDER_W
        self._sl_n = _FloatSlider("N na grupę", 10, 500, 40, 10, x0, 64, w, fmt=".0f")
        self._sl_d = _FloatSlider("Rozmiar efektu (d)", 0.0, 1.0, 0.40, 0.05, x0, 124, w)
        self._alpha_btn = _AlphaButtons(x0, _ALPHA_Y)
        self._power_surf: pygame.Surface | None = None
        self._popup = ContextPopup()
        self._register_popups()
        self._rebuild_curve()

    def _power(self) -> float:
        return compute_power(int(self._sl_n.value), self._sl_d.value, self._alpha_btn.value)

    def _min_n(self) -> int:
        return min_n_for_power(0.80, self._sl_d.value, self._alpha_btn.value)

    def _register_popups(self) -> None:
        self._popup.clear()
        self._popup.register(
            self._sl_n.rect,
            ContextInfo(
                title="N na grupę",
                body="Zwiększaj N, aby przesunąć punkt mocy wzdłuż krzywej w górę.",
                impact="Dla d = 0.20 i alfa = 0.05 potrzebujesz N ok. 394, żeby osiągnąć 80% mocy.",
            ),
        )
        self._popup.register(
            self._sl_d.rect,
            ContextInfo(
                title="Rozmiar efektu (d)",
                body="Mniejsze d wymaga dużo więcej uczestników. d = 0.50 wymaga ok. 4 razy mniej niż d = 0.20.",
                impact="Zdefiniuj minimalny klinicznie ważny efekt, zanim zaplanujesz badanie.",
            ),
        )
        self._popup.register(
            self._alpha_btn.rect,
            ContextInfo(
                title="Alfa",
                body="Zmiana alfa przesuwa całą krzywą mocy. Mniejsze alfa to mniej mocy przy tym samym N.",
                impact="alfa = 0.01 wymaga większego N niż alfa = 0.05, by osiągnąć tę samą moc.",
            ),
        )
        keys = ("cell_type1", "cell_power", "cell_correct", "cell_type2")
        for rect, key in zip(_cell_rects(), keys):
            self._popup.register(rect, _POPUPS_C[key])
        curve_rect = pygame.Rect(_RIGHT_X, _CURVE_Y, _RIGHT_W, _CURVE_H)
        self._popup.register(curve_rect, _POPUPS_C["power_curve"])

    def _rebuild_curve(self) -> None:
        alpha = self._alpha_btn.value
        d = self._sl_d.value
        n_cur = int(self._sl_n.value)
        n_80 = self._min_n()
        mark, ref = mpl_color(colors.PUZZLE), mpl_color(colors.TEXT_3)
        fig, ax = plt.subplots(figsize=(_RIGHT_W / _DPI, _CURVE_H / _DPI), dpi=_DPI, layout="tight")
        ns = np.arange(10, 501, 5)
        powers = [compute_power(int(n), d, alpha) for n in ns]
        ax.plot(ns, powers, color=mpl_color(colors.ACCENT_LIGHT), lw=2)
        ax.axhline(0.80, color=ref, lw=1.2, ls="--")
        ax.text(505, 0.80, "80%", color=mpl_color(colors.TEXT_2), va="center")
        p_cur = compute_power(n_cur, d, alpha)
        ax.axvline(n_cur, color=mark, lw=1.5, ls="--")
        ax.plot(n_cur, p_cur, "o", color=mark, ms=7)
        # The curve rises and bends right, so the space below-right of a point on it
        # is empty; near the right edge the label flips to below-left.
        right = n_cur <= 380
        ax.annotate(
            f"N = {n_cur}\n{p_cur * 100:.0f}%",
            (n_cur, p_cur),
            xytext=(10 if right else -10, -10),
            textcoords="offset points",
            ha="left" if right else "right",
            va="top",
            color=mark,
        )
        if n_80 < 500:
            p80 = compute_power(n_80, d, alpha)
            ax.plot(n_80, p80, "o", color=ref, ms=5)
            ax.annotate(
                f"N ok. {n_80}",
                (n_80, p80),
                xytext=(8, -6),
                textcoords="offset points",
                ha="left",
                va="top",
                color=mpl_color(colors.TEXT_2),
            )
        ax.set_xlim(10, 500)
        ax.set_ylim(0, 1.05)
        ax.set_xlabel("N na grupę")
        ax.set_ylabel(f"Moc (1 {_MINUS} beta)")
        ax.set_title("Krzywa mocy")
        style_axes(ax)
        self._power_surf = figure_to_surface(fig, (_RIGHT_W, _CURVE_H))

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
        if self._alpha_btn.handle_event(event):
            changed = True
        if changed:
            self._rebuild_curve()
            self._register_popups()

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_column(surface, pygame.Rect(0, 0, _LEFT_W, AREA_H), "Sandbox")
        self._draw_left_panel(surface)
        self._draw_matrix(surface)
        if self._power_surf:
            surface.blit(self._power_surf, (_RIGHT_X, _CURVE_Y))
        draw_footer(
            surface,
            _RIGHT_X + _RIGHT_W // 2,
            [((), "przeciągnij suwak"), ("PPM", "wyjaśnienie")],
        )
        self._popup.draw(surface)

    def _draw_left_panel(self, surface: pygame.Surface) -> None:
        self._sl_n.draw(surface)
        self._sl_d.draw(surface)
        self._alpha_btn.draw(surface)
        power = self._power()
        beta = 1.0 - power
        n_80 = self._min_n()
        draw_eyebrow(surface, (PAD, _ROWS_Y), "Wynik")
        rows = [
            (f"Moc (1 {_MINUS} beta)", f"{power * 100:.0f}%"),
            ("beta (błąd II)", f"{beta * 100:.0f}%"),
            ("alfa (błąd I)", f"{self._alpha_btn.value * 100:.0f}%"),
            ("N do mocy 80%", f"ok. {n_80}"),
        ]
        y = _ROWS_Y + 26
        for label, value in rows:
            draw_stat_row(surface, PAD, _LEFT_W - PAD, y, label, value)
            y += ROW_H
        if power < 0.50:
            d = self._sl_d.value
            draw_callout(
                surface,
                pygame.Rect(PAD, _CALLOUT_Y, _LEFT_W - 2 * PAD, 96),
                f"Za mała moc! {beta * 100:.0f}% szans, że przeoczysz prawdziwy efekt d = {d:.2f}.",
            )

    def _draw_matrix(self, surface: pygame.Surface) -> None:
        power = self._power()
        beta = 1.0 - power
        alpha = self._alpha_btn.value
        title = get_font_px(15, "medium").render(
            "Macierz błędów — konsekwencje Twoich parametrów", True, colors.TEXT_2
        )
        surface.blit(title, (_RIGHT_X, 12))
        cells = _cell_rects()
        for rect, header in zip(cells[:2], ("H0 prawdziwe", "H0 fałszywe")):
            draw_eyebrow(surface, (rect.x + 16, _CELL_Y0 - 22), header)
        row_font = get_font_px(14, "medium")
        for rect, label in zip(cells[::2], ("p < alfa", "p ≥ alfa")):
            text = row_font.render(label, True, colors.TEXT)
            surface.blit(text, (_RIGHT_X, rect.centery - text.get_height() // 2))
        contents = [
            (colors.ERROR, f"{alpha * 100:.0f}%", "Błąd I rodzaju", "Fałszywy alarm", "= alfa"),
            (
                colors.DONE,
                f"{power * 100:.0f}%",
                "Moc testu",
                "Trafne wykrycie",
                f"= 1 {_MINUS} beta",
            ),
            (
                colors.DONE,
                f"{(1 - alpha) * 100:.0f}%",
                "Poprawna decyzja",
                "Brak efektu — dobrze",
                f"= 1 {_MINUS} alfa",
            ),
            (colors.ERROR, f"{beta * 100:.0f}%", "Błąd II rodzaju", "Przeoczony efekt", "= beta"),
        ]
        big = get_font_px(28, "semibold")
        label_font = get_font_px(13, "medium")
        small = get_font_px(13)
        for rect, (bar, value, main, sub, eq) in zip(cells, contents):
            pygame.draw.rect(surface, colors.SURFACE, rect, border_radius=8)
            pygame.draw.rect(surface, colors.LINE, rect, 1, border_radius=8)
            pygame.draw.rect(
                surface,
                bar,
                (rect.x, rect.y, rect.w, _CELL_BAR_H),
                border_top_left_radius=8,
                border_top_right_radius=8,
            )
            x = rect.x + 16
            surface.blit(big.render(value, True, colors.TEXT), (x, rect.y + 14))
            surface.blit(label_font.render(main, True, colors.TEXT), (x, rect.y + 54))
            surface.blit(small.render(sub, True, colors.TEXT_2), (x, rect.y + 72))
            surface.blit(small.render(eq, True, colors.TEXT_2), (x, rect.y + 88))

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return None
