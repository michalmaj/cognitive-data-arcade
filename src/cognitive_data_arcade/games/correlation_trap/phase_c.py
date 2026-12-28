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
from cognitive_data_arcade.games.correlation_trap.phase_a import display_strength
from cognitive_data_arcade.games.correlation_trap.simulator import (
    _SANDBOX_VARS,
    CorrResult,
    _sandbox_corr,
    _sandbox_seed,
    generate_correlated,
)
from cognitive_data_arcade.ui.lab_panel import (
    AREA_H,
    AREA_W,
    PAD,
    draw_card,
    draw_footer,
    draw_key_value,
    draw_stat_row,
    fmt_signed,
)
from cognitive_data_arcade.ui.widgets import BUTTON_H, button_size, draw_button, draw_chevron

_SIDE = 16
_TOP_H = 64
_DD_Y = (_TOP_H - 40) // 2
_DD_H = 40
_DD_W = 200
_LABEL_PX = 15
_ROW_H = 28  # dropdown row height
_SWAP = "Zamień osie"
_CHART_X = _SIDE
_CHART_Y = _TOP_H + 8
_CHART_W = 684
_CHART_H = AREA_H - 48 - _CHART_Y - 8
_STATS = pygame.Rect(
    _CHART_X + _CHART_W + _SIDE, _CHART_Y, AREA_W - PAD - (_CHART_X + _CHART_W + _SIDE), 260
)
_HINT = "wypróbuj różne pary — znajdź najsilniejszą i najsłabszą korelację"
_DPI = 100

_POPUPS_C: dict[str, ContextInfo] = {
    "dropdown_x": ContextInfo(
        title="Zmienna X (oś pozioma)",
        body=(
            "Zmienna X to predyktor lub niezależna w układzie.\n"
            "Tu wybierasz, co wyświetlić na osi poziomej wykresu."
        ),
        impact="Zamiana X i Y nie zmienia r Pearsona (jest symetryczny)!",
    ),
    "dropdown_y": ContextInfo(
        title="Zmienna Y (oś pionowa)",
        body=(
            "Zmienna Y to wynik lub zależna w układzie.\n"
            "Tu wybierasz, co wyświetlić na osi pionowej wykresu."
        ),
        impact="Zamiana X i Y nie zmienia r Pearsona (jest symetryczny)!",
    ),
    "scatter": ContextInfo(
        title="Eksploracja par zmiennych",
        body=(
            "Sandbox pozwala zestawić dowolne dwie zmienne.\n"
            "Znajdź pary z r > 0.8 — przyczynowość czy zmienna ukryta?"
        ),
        impact="Wysoka r w danych obserwacyjnych prawie zawsze wymaga wyjaśnienia.",
    ),
    "r_hero": ContextInfo(
        title="r Pearsona dla wybranej pary",
        body=(
            "Obliczony na 120 syntetycznych punktach danych.\n"
            "Dane odzwierciedlają realistyczne korelacje z literatury."
        ),
        impact="Porównaj kilka par — znajdź najsilniejszą i najsłabszą korelację!",
    ),
    "r2_display": ContextInfo(
        title="R² dla wybranej pary",
        body=(
            "R² mówi, jaki % zmienności Y wyjaśnia zmienna X.\n"
            "R² = 0.77 oznacza, że X „odpowiada” za 77% wariancji Y."
        ),
        impact="Ale „wyjaśniać” nie znaczy „powodować”!",
    ),
    "swap_btn": ContextInfo(
        title="Zamień osie",
        body=("Zamienia X i Y miejscami. Wykres się obraca,\nale r Pearsona pozostaje identyczne!"),
        impact="Dowód, że korelacja Pearsona jest symetryczna: r(X,Y) = r(Y,X).",
    ),
    "strength_label": ContextInfo(
        title="Siła korelacji",
        body=("|r| < 0.3 słaba; 0.3–0.5 umiarkowana;\n0.5–0.7 silna; > 0.7 bardzo silna."),
        impact="Znalazłeś pary z różną siłą? Zastanów się, co je łączy!",
    ),
}


class _Dropdown:
    """Simple dropdown widget — no external library."""

    def __init__(
        self,
        x: int,
        y: int,
        w: int,
        h: int,
        vars: list[dict],
        initial_idx: int = 0,
    ) -> None:
        self._x, self._y, self._w, self._h = x, y, w, h
        self._vars = vars
        self._selected = initial_idx
        self._open = False
        self._hover = -1

    @property
    def selected_key(self) -> str:
        return self._vars[self._selected]["key"]

    @property
    def selected_label(self) -> str:
        return self._vars[self._selected]["label"]

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(self._x, self._y, self._w, self._h)

    @property
    def is_open(self) -> bool:
        return self._open

    def select_key(self, key: str) -> None:
        for i, v in enumerate(self._vars):
            if v["key"] == key:
                self._selected = i
                return

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEMOTION:
            if self._open:
                for i in range(len(self._vars)):
                    row = pygame.Rect(self._x, self._y + self._h + i * _ROW_H, self._w, _ROW_H)
                    if row.collidepoint(event.pos):
                        self._hover = i
                        return True
                self._hover = -1
            return False
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return False
        pos = event.pos
        if pygame.Rect(self._x, self._y, self._w, self._h).collidepoint(pos):
            self._open = not self._open
            return True
        if self._open:
            for i in range(len(self._vars)):
                row = pygame.Rect(self._x, self._y + self._h + i * _ROW_H, self._w, _ROW_H)
                if row.collidepoint(pos):
                    self._selected = i
                    self._open = False
                    self._hover = -1
                    return True
            self._open = False
        return False

    def draw(self, surface: pygame.Surface) -> None:
        font = get_font_px(_LABEL_PX)
        box = self.rect
        pygame.draw.rect(surface, colors.SURFACE, box, border_radius=8)
        pygame.draw.rect(surface, colors.KEYCAP_BORDER, box, 1, border_radius=8)
        label = font.render(self.selected_label, True, colors.TEXT)
        surface.blit(label, (box.x + 12, box.centery - label.get_height() // 2))
        draw_chevron(
            surface, (box.right - 16, box.centery), "down" if self._open else "right", colors.TEXT_3
        )
        if not self._open:
            return
        menu = pygame.Rect(box.x, box.bottom, box.w, len(self._vars) * _ROW_H)
        pygame.draw.rect(surface, colors.SURFACE_2, menu)
        for i, v in enumerate(self._vars):
            row = pygame.Rect(box.x, box.bottom + i * _ROW_H, box.w, _ROW_H)
            if i == self._hover:
                pygame.draw.rect(surface, colors.ACCENT_BG, row)
            col = colors.ACCENT_LIGHT if i == self._selected else colors.TEXT
            text = font.render(v["label"], True, col)
            surface.blit(text, (row.x + 12, row.centery - text.get_height() // 2))
        pygame.draw.rect(surface, colors.LINE, menu, 1)


class PhaseCScene(Scene):
    def __init__(self) -> None:
        self._done = False
        label_w = get_font_px(_LABEL_PX).size("Oś X")[0] + 10
        x_dd = _SIDE + label_w
        y_label = x_dd + _DD_W + 24
        y_dd = y_label + label_w
        self._labels = ((_SIDE, "Oś X"), (y_label, "Oś Y"))
        self._dd_x = _Dropdown(x_dd, _DD_Y, _DD_W, _DD_H, _SANDBOX_VARS, 0)
        self._dd_y = _Dropdown(y_dd, _DD_Y, _DD_W, _DD_H, _SANDBOX_VARS, 1)
        self._swap_rect = pygame.Rect(
            (y_dd + _DD_W + 16, (_TOP_H - BUTTON_H) // 2), button_size(_SWAP)
        )
        self._result: CorrResult | None = None
        self._chart_surf: pygame.Surface | None = None
        self._popup = ContextPopup()
        self._regenerate()
        self._register_popups()

    def _x_key(self) -> str:
        return self._dd_x.selected_key

    def _y_key(self) -> str:
        return self._dd_y.selected_key

    def _x_label(self) -> str:
        return self._dd_x.selected_label

    def _y_label(self) -> str:
        return self._dd_y.selected_label

    def _regenerate(self) -> None:
        xk, yk = self._x_key(), self._y_key()
        r = _sandbox_corr(xk, yk)
        seed = _sandbox_seed(xk, yk)
        self._result = generate_correlated(r, noise=0.0, n=120, seed=seed)
        self._chart_surf = _render_chart(self._result, self._x_label(), self._y_label())

    def _register_popups(self) -> None:
        self._popup.clear()
        scatter_r = pygame.Rect(_CHART_X, _CHART_Y, _CHART_W, _CHART_H)
        r_hero_r = pygame.Rect(_STATS.x, _STATS.y + 40, _STATS.w, 48)
        str_r = pygame.Rect(_STATS.x, _STATS.y + 100, _STATS.w, 28)
        r2_r = str_r.move(0, 32)
        self._popup.register(self._dd_x.rect, _POPUPS_C["dropdown_x"])
        self._popup.register(self._dd_y.rect, _POPUPS_C["dropdown_y"])
        self._popup.register(scatter_r, _POPUPS_C["scatter"])
        self._popup.register(r_hero_r, _POPUPS_C["r_hero"])
        self._popup.register(r2_r, _POPUPS_C["r2_display"])
        self._popup.register(self._swap_rect, _POPUPS_C["swap_btn"])
        self._popup.register(str_r, _POPUPS_C["strength_label"])

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._popup.handle_event(event):
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._swap_rect.collidepoint(event.pos):
                xk, yk = self._x_key(), self._y_key()
                self._dd_x.select_key(yk)
                self._dd_y.select_key(xk)
                self._regenerate()
                self._register_popups()
                return
        changed_x = self._dd_x.handle_event(event)
        changed_y = self._dd_y.handle_event(event)
        if changed_x or changed_y:
            # prevent same variable on both axes
            if self._x_key() == self._y_key():
                keys = [v["key"] for v in _SANDBOX_VARS]
                next_idx = (keys.index(self._y_key()) + 1) % len(keys)
                self._dd_y.select_key(keys[next_idx])
            self._regenerate()
            self._register_popups()

    def update(self, dt_ms: float) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def draw(self, surface: pygame.Surface, offset_y: int = 0) -> None:
        area = pygame.Surface((AREA_W, AREA_H))
        area.fill(colors.CANVAS)

        font = get_font_px(_LABEL_PX)
        for x, text in self._labels:
            label = font.render(text, True, colors.TEXT_2)
            area.blit(label, (x, _TOP_H // 2 - label.get_height() // 2))
        draw_button(area, self._swap_rect.topleft, _SWAP, "secondary")

        if self._chart_surf:
            area.blit(self._chart_surf, (_CHART_X, _CHART_Y))
        if self._result:
            _draw_stats_panel(area, self._result)
        draw_footer(area, AREA_W // 2, [((), _HINT), ("PPM", "wyjaśnienie")])

        # dropdowns drawn LAST so they overlay the scatter
        self._dd_x.draw(area)
        self._dd_y.draw(area)

        self._popup.draw(area)
        surface.blit(area, (0, offset_y))


def _draw_stats_panel(surface: pygame.Surface, result: CorrResult) -> None:
    draw_card(surface, _STATS, "r Pearsona")
    draw_key_value(surface, (_STATS.x + 16, _STATS.y + 46), fmt_signed(result.r, 3))
    x, right = _STATS.x + 16, _STATS.right - 16
    draw_stat_row(surface, x, right, _STATS.y + 104, "Siła", display_strength(result.strength))
    draw_stat_row(surface, x, right, _STATS.y + 136, "R²", f"{result.r2:.3f}")


def _render_chart(result: CorrResult, x_label: str, y_label: str) -> pygame.Surface:
    fig, ax = plt.subplots(figsize=(_CHART_W / _DPI, _CHART_H / _DPI), dpi=_DPI, layout="tight")
    ax.scatter(result.x, result.y, color=mpl_color(colors.ACCENT_LIGHT), alpha=0.7, s=20)
    if abs(result.r) > 0.05:
        m = float(result.r * result.y.std() / max(1e-9, result.x.std()))
        b = float(result.y.mean() - m * result.x.mean())
        x_line = [float(result.x.min()), float(result.x.max())]
        ax.plot(
            x_line, [m * xv + b for xv in x_line], color=mpl_color(colors.TEXT_3), linestyle="--"
        )
    ax.set_xlabel(x_label)
    ax.set_ylabel(y_label)
    ax.set_xticks([])
    ax.set_yticks([])
    style_axes(ax)
    return figure_to_surface(fig, (_CHART_W, _CHART_H))
