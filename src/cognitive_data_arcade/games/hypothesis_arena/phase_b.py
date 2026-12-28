# src/cognitive_data_arcade/games/hypothesis_arena/phase_b.py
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
from cognitive_data_arcade.games.hypothesis_arena.simulator import (
    _SCENARIOS,
    TwoGroupResult,
    compute_power,
    generate_two_groups,
    min_n_for_power,
    strength_label,
)
from cognitive_data_arcade.games.hypothesis_arena.widgets import _AlphaButtons, _FloatSlider
from cognitive_data_arcade.ui.lab_panel import (
    AREA_H,
    AREA_W,
    PAD,
    ROW_H,
    draw_card,
    draw_footer,
    draw_stat_row,
    fmt_minus,
)
from cognitive_data_arcade.ui.widgets import (
    BUTTON_H,
    button_size,
    draw_button,
    draw_mark,
    wrap_text,
)

_SCENARIO_CARD = pygame.Rect(PAD, 16, AREA_W - 2 * PAD, 120)
_TOP_H = _SCENARIO_CARD.bottom + 16
_BOTTOM = AREA_H - 48 - 8
_SCAT_X = PAD
_SCAT_W = 560
_SCAT_H = _BOTTOM - _TOP_H
_DESIGN = pygame.Rect(
    _SCAT_X + _SCAT_W + 16, _TOP_H, AREA_W - PAD - (_SCAT_X + _SCAT_W + 16), _SCAT_H
)
_CX = _DESIGN.x + 16
_CW = _DESIGN.w - 32 - 60  # leaves room for the slider value inside the card
_SLIDER_Y = _DESIGN.y + 44
_ALPHA_Y = _SLIDER_Y + 60
_RUN_Y = _ALPHA_Y + 74
_ROWS_Y = _RUN_Y + BUTTON_H + 16
_FEEDBACK_Y = _ROWS_Y + 4 * ROW_H + 8
_MARK = 20
_RUN = "Uruchom eksperyment"
_TITLE_PX = 20
_BODY_PX = 14
_DPI = 100


def _make_n_slider(x: int, y: int, w: int, max_n: int) -> _FloatSlider:
    default = min(30, max_n)
    return _FloatSlider("N na grupę", 10, max_n, default, 10, x, y, w, fmt=".0f")


class PhaseBScene(Scene):
    def __init__(self) -> None:
        self._done = False
        self._scenario_idx = 0
        self._state = "waiting"
        self._result: TwoGroupResult | None = None
        self._chart_surf: pygame.Surface | None = None
        self._score = 0
        self._sl_n = _make_n_slider(_CX, _SLIDER_Y, _CW, _SCENARIOS[0].max_n)
        self._alpha_btn = _AlphaButtons(_CX, _ALPHA_Y)

    @property
    def _scenario(self):
        return _SCENARIOS[self._scenario_idx]

    def _run_experiment(self) -> None:
        sc = self._scenario
        n = int(self._sl_n.value)
        alpha = self._alpha_btn.value
        self._result = generate_two_groups(n=n, true_d=sc.true_d, seed=sc.seed + n)
        self._chart_surf = self._render_scatter(n, alpha)
        self._state = "revealed"

    def _render_scatter(self, n: int, alpha: float) -> pygame.Surface:
        r = self._result
        ctrl, treat = mpl_color(colors.ACCENT_LIGHT), mpl_color(colors.LAB)
        fig, ax = plt.subplots(figsize=(_SCAT_W / _DPI, _SCAT_H / _DPI), dpi=_DPI, layout="tight")
        if r is not None:
            rng = np.random.default_rng(12)
            jit = rng.uniform(-0.18, 0.18, n)
            ax.scatter(jit, r.x_ctrl, s=14, alpha=0.7, color=ctrl, label="Kontrola")
            ax.scatter(jit + 1.0, r.x_treat, s=14, alpha=0.7, color=treat, label="Interwencja")
            ax.hlines(r.x_ctrl.mean(), -0.28, 0.28, colors=ctrl, lw=2.5)
            ax.hlines(r.x_treat.mean(), 0.72, 1.28, colors=treat, lw=2.5)
            ax.set_xticks([0, 1])
            ax.set_xticklabels([f"Kontrola\nN = {n}", f"Interwencja\nN = {n}"])
            ax.text(
                0.98,
                0.97,
                f"p = {r.p_value:.4f}",
                transform=ax.transAxes,
                ha="right",
                va="top",
                color=mpl_color(colors.TEXT),
                fontweight="bold",
            )
        ax.legend(
            facecolor=mpl_color(colors.SURFACE),
            edgecolor=mpl_color(colors.LINE),
            labelcolor=mpl_color(colors.TEXT_2),
        )
        style_axes(ax)
        return figure_to_surface(fig, (_SCAT_W, _SCAT_H))

    def _power(self) -> float:
        return compute_power(int(self._sl_n.value), self._scenario.true_d, self._alpha_btn.value)

    def _is_well_designed(self) -> bool:
        r = self._result
        alpha = self._alpha_btn.value
        sc = self._scenario
        if sc.true_d == 0.0:
            return r is not None and r.p_value >= alpha
        return self._power() >= 0.80

    def _feedback(self) -> tuple[str, tuple]:
        """The verdict on the student's design and its colour: DONE, PUZZLE or ERROR."""
        r = self._result
        alpha = self._alpha_btn.value
        sc = self._scenario
        power = self._power()
        pct = f"{power * 100:.0f}%"
        if sc.true_d == 0.0:
            if r.p_value >= alpha:
                return "Poprawnie — brak efektu, brak istotności", colors.DONE
            return "Fałszywy alarm! d = 0.00, ale p < alfa", colors.ERROR
        if r.p_value < alpha and abs(r.cohens_d) < 0.20:
            return "Pułapka! p < alfa, ale d trywialny", colors.ERROR
        if power >= 0.80:
            return f"Dobrze zaprojektowany eksperyment (moc {pct})", colors.DONE
        if power >= 0.50:
            return f"Moc brzegowa ({pct}) — ryzykowny projekt", colors.PUZZLE
        return f"Za mała moc ({pct}) — prawdziwy efekt przeoczony", colors.ERROR

    def _run_rect(self) -> pygame.Rect:
        return pygame.Rect((_CX, _RUN_Y), button_size(_RUN))

    def _next_label(self) -> str:
        return "Zagraj ponownie" if self._scenario_idx == len(_SCENARIOS) - 1 else "Dalej"

    def _next_rect(self) -> pygame.Rect:
        w, _ = button_size(self._next_label())
        return pygame.Rect(_CX, _DESIGN.bottom - 16 - BUTTON_H, w, BUTTON_H)

    def _advance(self) -> None:
        if self._is_well_designed():
            self._score += 1
        if self._scenario_idx < len(_SCENARIOS) - 1:
            self._scenario_idx += 1
        else:
            self._scenario_idx = 0
            self._score = 0
        self._state = "waiting"
        self._result = None
        self._chart_surf = None
        self._sl_n = _make_n_slider(_CX, _SLIDER_Y, _CW, self._scenario.max_n)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if self._run_rect().collidepoint(pos):
                self._run_experiment()
                return
            # next/restart button (only in revealed state)
            if self._state == "revealed":
                if self._next_rect().collidepoint(pos):
                    self._advance()
                    return
            # slider
            self._sl_n.handle_mousedown(pos)
        elif event.type == pygame.MOUSEMOTION:
            self._sl_n.handle_mousemotion(event.pos, event.buttons)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._sl_n._dragging = False
        self._alpha_btn.handle_event(event)

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        self._draw_top_bar(surface)
        if self._state == "waiting":
            self._draw_waiting(surface)
        elif self._chart_surf:
            surface.blit(self._chart_surf, (_SCAT_X, _TOP_H))
        self._draw_controls(surface)
        if self._state == "revealed" and self._result is not None:
            self._draw_verdict(surface)
        else:
            draw_footer(
                surface,
                _SCAT_X + _SCAT_W // 2,
                [((), "ustaw N i alfa, potem kliknij Uruchom eksperyment")],
            )

    def _draw_top_bar(self, surface: pygame.Surface) -> None:
        sc = self._scenario
        card = _SCENARIO_CARD
        y = draw_card(surface, card, f"Scenariusz {self._scenario_idx + 1} / {len(_SCENARIOS)}")
        chip = get_font_px(13).render(f"max N = {sc.max_n}", True, colors.TEXT_3)
        surface.blit(chip, (card.right - 16 - chip.get_width(), card.y + 16))
        title = get_font_px(_TITLE_PX, "semibold").render(sc.title_pl, True, colors.TEXT)
        surface.blit(title, (card.x + 16, y - 4))
        y += title.get_height() + 2
        body = get_font_px(_BODY_PX)
        for line in wrap_text(sc.context_pl, body, card.w - 32)[:2]:
            surface.blit(body.render(line, True, colors.TEXT_2), (card.x + 16, y))
            y += body.get_linesize()

    def _draw_waiting(self, surface: pygame.Surface) -> None:
        area = pygame.Rect(_SCAT_X, _TOP_H, _SCAT_W, _SCAT_H)
        pygame.draw.rect(surface, colors.SURFACE, area, border_radius=8)
        msg = get_font_px(17).render("Uruchom eksperyment, żeby zobaczyć dane", True, colors.TEXT_2)
        surface.blit(msg, msg.get_rect(center=area.center))

    def _draw_controls(self, surface: pygame.Surface) -> None:
        draw_card(surface, _DESIGN, "Zaprojektuj eksperyment")
        self._sl_n.draw(surface)
        self._alpha_btn.draw(surface)
        draw_button(surface, self._run_rect().topleft, _RUN, "primary")

    def _draw_verdict(self, surface: pygame.Surface) -> None:
        r = self._result
        alpha = self._alpha_btn.value
        power = self._power()
        n_80 = min_n_for_power(0.80, self._scenario.true_d, alpha)
        right = _DESIGN.right - 16
        rows = [
            ("p-value", f"{r.p_value:.4f}"),
            ("Cohen's d", f"{fmt_minus(r.cohens_d, 3)} ({strength_label(r.cohens_d)})"),
            ("Moc testu", f"{power * 100:.0f}%"),
            ("N do mocy 80%", f"ok. {n_80}"),
        ]
        y = _ROWS_Y
        for label, value in rows:
            draw_stat_row(surface, _CX, right, y, label, value)
            y += ROW_H
        # feedback: a mark and the verdict on the design
        msg, color = self._feedback()
        mark = pygame.Rect(_CX, _FEEDBACK_Y + 2, _MARK, _MARK)
        draw_mark(surface, mark, color == colors.DONE)
        font = get_font_px(15, "medium")
        ty = _FEEDBACK_Y
        for line in wrap_text(msg, font, right - mark.right - 10)[:2]:
            surface.blit(font.render(line, True, color), (mark.right + 10, ty))
            ty += font.get_linesize()
        nxt = self._next_rect()
        draw_button(surface, nxt.topleft, self._next_label(), "primary")
        score = get_font_px(15, "medium").render(
            f"Wynik: {self._score} / {len(_SCENARIOS)}", True, colors.TEXT_2
        )
        surface.blit(score, (right - score.get_width(), nxt.centery - score.get_height() // 2))

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return None
