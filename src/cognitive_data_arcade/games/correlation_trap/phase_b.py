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
    _SCENARIOS,
    Scenario,
    generate_correlated,
)
from cognitive_data_arcade.ui.lab_panel import (
    AREA_H,
    AREA_W,
    PAD,
    draw_card,
    draw_footer,
    draw_key_value,
    fmt_signed,
)
from cognitive_data_arcade.ui.widgets import (
    BUTTON_H,
    button_size,
    draw_button,
    draw_eyebrow,
    draw_mark,
    draw_trial_progress,
    wrap_text,
)

_SIDE = 16
_CLAIM_Y = 36
_CLAIM_PX = 17
_TOP_H = 92
_BTN_Y = AREA_H - 48 - BUTTON_H
_BTN_GAP = 10
_CHART_X = _SIDE
_CHART_W = 684
_CHART_H = _BTN_Y - 16 - _TOP_H
_VERDICT = pygame.Rect(
    _CHART_X + _CHART_W + _SIDE, _TOP_H, AREA_W - PAD - (_CHART_X + _CHART_W + _SIDE), 580
)
_VERDICT_PX = 20
_BODY_PX = 14
_MARK = 22
_DPI = 100
_YES, _NO, _NEXT, _AGAIN = (
    "TAK — przyczynowość",
    "NIE — pułapka",
    "Dalej",
    "Zagraj jeszcze raz",
)
_HINT = "wybierz TAK lub NIE, potem kliknij Dalej"

_POPUPS_B: dict[str, ContextInfo] = {
    "scatter": ContextInfo(
        title="Scatter — wykres korelacji",
        body=(
            "r pokazuje siłę liniowego związku między zmiennymi.\n"
            "Nie mówi nic o kierunku przyczynowości!"
        ),
        impact="Wysoka korelacja jest konieczna, ale nie wystarczająca dla przyczynowości.",
    ),
    "btn_yes": ContextInfo(
        title="Przyczynowość (causation)",
        body=(
            "A → B gdy manipulacja A (eksperyment) zmienia B.\n"
            "Wymaga: temporalność, siłę, specyficzność, koherencję."
        ),
        impact="Tylko eksperymenty z randomizacją (RCT) pozwalają wnioskować o przyczynowości.",
    ),
    "btn_no": ContextInfo(
        title="Korelacja bez przyczynowości",
        body=(
            "Przyczyny korelacji bez związku przyczynowego:\n"
            "1) Zmienna ukryta  2) Przypadek (małe N)  3) Trend czasowy"
        ),
        impact="Liczba obserwacji nie wyklucza zmiennej ukrytej!",
    ),
    "confound_reveal": ContextInfo(
        title="Zmienna ukryta (confounding variable)",
        body=(
            "Trzecia zmienna Z wpływa zarówno na X, jak i na Y.\n"
            "Powoduje pozorną korelację X↔Y bez związku przyczynowego."
        ),
        impact="Kontroluj zmienne ukryte przez randomizację lub dopasowywanie.",
    ),
    "r_display": ContextInfo(
        title="Interpretacja wyświetlanego r",
        body=(
            "Wysoka r NIE dowodzi przyczynowości.\n"
            "Lody i utonięcia mają r = 0.88, ale lody nie zabijają!"
        ),
        impact="Siła korelacji nie informuje o mechanizmie przyczynowym.",
    ),
}


class PhaseBScene(Scene):
    def __init__(self) -> None:
        self._done = False
        self._idx = 0
        self._correct = 0
        self._state = "waiting"  # "waiting" | "revealed" | "summary"
        self._was_correct = False
        self._chart_surf: pygame.Surface | None = None
        self._popup = ContextPopup()
        self._btn_rects: list[pygame.Rect] = []
        self._mark_rect = pygame.Rect(_VERDICT.x + 16, _VERDICT.y + 46, _MARK, _MARK)
        self._load_scenario()

    def _scenario(self) -> Scenario:
        return _SCENARIOS[self._idx]

    def _load_scenario(self) -> None:
        s = self._scenario()
        seed = hash(s.key) & 0xFFFF
        result = generate_correlated(s.r_display, noise=0.0, n=s.n, seed=seed)
        self._chart_surf = _render_chart(result, s.r_display)
        self._state = "waiting"
        self._was_correct = False
        self._build_button_rects()
        self._register_popups()

    def _build_button_rects(self) -> None:
        yes = pygame.Rect((_CHART_X, _BTN_Y), button_size(_YES))
        no = pygame.Rect((yes.right + _BTN_GAP, _BTN_Y), button_size(_NO))
        nxt_w, _ = button_size(_NEXT)
        nxt = pygame.Rect(_VERDICT.x + 16, _VERDICT.bottom - 16 - BUTTON_H, nxt_w, BUTTON_H)
        self._btn_rects = [yes, no, nxt]

    def _restart_rect(self) -> pygame.Rect:
        rect = pygame.Rect((0, 0), button_size(_AGAIN))
        rect.center = (AREA_W // 2, AREA_H // 2 + 70)
        return rect

    def _register_popups(self) -> None:
        self._popup.clear()
        scatter_rect = pygame.Rect(_CHART_X, _TOP_H, _CHART_W, _CHART_H)
        r_rect = pygame.Rect(_CHART_X + _CHART_W - 120, _TOP_H + 8, 112, 26)
        self._popup.register(scatter_rect, _POPUPS_B["scatter"])
        self._popup.register(self._btn_rects[0], _POPUPS_B["btn_yes"])
        self._popup.register(self._btn_rects[1], _POPUPS_B["btn_no"])
        self._popup.register(r_rect, _POPUPS_B["r_display"])

    def _answer(self, is_yes: bool) -> None:
        s = self._scenario()
        self._was_correct = is_yes == s.is_causal
        if self._was_correct:
            self._correct += 1
        self._state = "revealed"
        confound_rect = pygame.Rect(_VERDICT.x, _VERDICT.y + 108, _VERDICT.w, 52)
        self._popup.register(confound_rect, _POPUPS_B["confound_reveal"])

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._popup.handle_event(event):
            return
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        pos = event.pos
        if self._state == "waiting":
            if self._btn_rects[0].collidepoint(pos):
                self._answer(True)
            elif self._btn_rects[1].collidepoint(pos):
                self._answer(False)
        elif self._state == "revealed":
            if self._btn_rects[2].collidepoint(pos):
                self._idx += 1
                if self._idx >= len(_SCENARIOS):
                    self._state = "summary"
                else:
                    self._load_scenario()
        elif self._state == "summary" and self._restart_rect().collidepoint(pos):
            self._idx = 0
            self._correct = 0
            self._load_scenario()

    def update(self, dt_ms: float) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def draw(self, surface: pygame.Surface, offset_y: int = 0) -> None:
        area = pygame.Surface((AREA_W, AREA_H))
        area.fill(colors.CANVAS)

        if self._state == "summary":
            self._draw_summary(area)
        else:
            self._draw_quiz(area)
            items: list = [((), _HINT)] if self._state == "waiting" else []
            draw_footer(area, _CHART_X + _CHART_W // 2, [*items, ("PPM", "wyjaśnienie")])

        self._popup.draw(area)
        surface.blit(area, (0, offset_y))

    def _draw_quiz(self, area: pygame.Surface) -> None:
        s = self._scenario()
        total = len(_SCENARIOS)
        draw_trial_progress(area, self._idx, total, f"Stwierdzenie {self._idx + 1} / {total}")
        font = get_font_px(_CLAIM_PX, "medium")
        y = _CLAIM_Y
        for line in wrap_text(s.claim_pl, font, AREA_W - 2 * _SIDE)[:2]:
            area.blit(font.render(line, True, colors.TEXT), (_SIDE, y))
            y += font.get_linesize()

        if self._chart_surf:
            area.blit(self._chart_surf, (_CHART_X, _TOP_H))

        if self._state == "waiting":
            draw_button(area, self._btn_rects[0].topleft, _YES, "secondary")
            draw_button(area, self._btn_rects[1].topleft, _NO, "secondary")
        else:
            self._draw_verdict(area, s)

    def _draw_verdict(self, area: pygame.Surface, s: Scenario) -> None:
        x = _VERDICT.x + 16
        draw_card(area, _VERDICT, "Werdykt")
        draw_mark(area, self._mark_rect, self._was_correct)
        color = colors.DONE if self._was_correct else colors.ERROR
        verdict = get_font_px(_VERDICT_PX, "semibold").render(
            "Dobrze!" if self._was_correct else "Źle", True, color
        )
        area.blit(
            verdict,
            (self._mark_rect.right + 10, self._mark_rect.centery - verdict.get_height() // 2),
        )
        truth = "To przyczynowość." if s.is_causal else "To pułapka."
        medium = get_font_px(15, "medium")
        area.blit(medium.render(truth, True, colors.TEXT), (x, _VERDICT.y + 80))
        y = _VERDICT.y + 116
        if s.confound_pl:
            draw_eyebrow(area, (x, y), "Zmienna ukryta")
            area.blit(medium.render(s.confound_pl, True, colors.TEXT), (x, y + 20))
            y += 56
        body = get_font_px(_BODY_PX)
        bottom = self._btn_rects[2].top - 12
        for paragraph in s.explanation_pl.split("\n"):
            for line in wrap_text(paragraph, body, _VERDICT.w - 32):
                if y + body.get_linesize() > bottom:
                    break
                area.blit(body.render(line, True, colors.TEXT_2), (x, y))
                y += body.get_linesize()
        draw_button(area, self._btn_rects[2].topleft, _NEXT, "primary")

    def _draw_summary(self, area: pygame.Surface) -> None:
        total = len(_SCENARIOS)
        card = pygame.Rect(0, 0, 420, 220)
        card.center = (AREA_W // 2, AREA_H // 2)
        draw_card(area, card, "Wynik")
        value = draw_key_value(area, (card.x + 16, card.y + 50), f"{self._correct} / {total}")
        caption = get_font_px(15).render("poprawnych odpowiedzi", True, colors.TEXT_2)
        area.blit(caption, (value.right + 12, value.bottom - caption.get_height() - 4))
        draw_button(area, self._restart_rect().topleft, _AGAIN, "primary")


def _render_chart(result, r_display: float) -> pygame.Surface:
    fig, ax = plt.subplots(figsize=(_CHART_W / _DPI, _CHART_H / _DPI), dpi=_DPI, layout="tight")
    ax.scatter(result.x, result.y, color=mpl_color(colors.ACCENT_LIGHT), alpha=0.7, s=18)
    m = float(r_display * result.y.std() / max(1e-9, result.x.std()))
    b = float(result.y.mean() - m * result.x.mean())
    x_line = [float(result.x.min()), float(result.x.max())]
    ax.plot(x_line, [m * xv + b for xv in x_line], color=mpl_color(colors.TEXT_3), linestyle="--")
    ax.text(
        0.98,
        0.98,
        f"r = {fmt_signed(r_display, 2)}",
        transform=ax.transAxes,
        color=mpl_color(colors.TEXT),
        va="top",
        ha="right",
    )
    ax.set_xticks([])
    ax.set_yticks([])
    style_axes(ax)
    return figure_to_surface(fig, (_CHART_W, _CHART_H))
