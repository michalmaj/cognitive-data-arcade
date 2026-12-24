from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.chart import figure_to_surface, mpl_color, style_axes
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.ui.widgets import button_size, draw_button, draw_eyebrow, wrap_text

_W, _H = 1024, 768
_TOP_H = 60
_TITLE_PX = 24
_SCORE_PX = 40
_UNIT_PX = 14
_ROW_PX = 15
_MSG_PX = 15
_MSG_W = 760
_COLS = [120, 260, 420]  # x of each table column (a list: 3-int tuples read as RGB)
_REPLAY_LABEL = "Zagraj ponownie"

_MSG_GREEN = "Świetna intuicja! Cechy z wyraźnym trendem rzeczywiście pomagają modelom."
_MSG_ORANGE = "Nieźle! Słabe korelacje są trudne do wychwycenia — modele też mają z tym problem."
_MSG_RED = "Selekcja cech jest trudna! Sprawdź, które cechy cię zaskoczyły."


class PhaseCScene(Scene):
    def __init__(
        self,
        session_score: int,
        round_results: list[tuple[int, int, int]],  # (correct, total, score) per round
    ) -> None:
        self._session_score = session_score
        self._round_results = round_results
        self._done = False
        self._next: Scene | None = None
        self._chart_surf = self._render_bar_chart()

    def _render_bar_chart(self) -> pygame.Surface:
        rounds = [f"R{i + 1}" for i in range(len(self._round_results))]
        scores = [r[2] for r in self._round_results]
        fig, ax = plt.subplots(figsize=(6, 2), dpi=100)
        ax.bar(rounds, scores, color=mpl_color(colors.ACCENT_LIGHT), width=0.5)
        ax.set_ylim(0, max(scores or [1]) * 1.25)
        ax.tick_params(labelsize=8)
        style_axes(ax)
        return figure_to_surface(fig, (600, 200))

    def _replay_rect(self) -> pygame.Rect:
        rect = pygame.Rect((0, _H - 70), button_size(_REPLAY_LABEL))
        rect.centerx = _W // 2
        return rect

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._replay_rect().collidepoint(event.pos):
                from cognitive_data_arcade.games.feature_hunter.phase_a import PhaseAScene

                self._next = PhaseAScene()
                self._done = True

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    @staticmethod
    def _result_color(correct: int, total: int) -> colors.RGB:
        if correct == total:
            return colors.DONE
        return colors.PUZZLE if correct >= total - 1 else colors.ERROR

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        pygame.draw.rect(surface, colors.SURFACE, (0, 0, _W, _TOP_H))
        pygame.draw.line(surface, colors.LINE, (0, _TOP_H - 1), (_W, _TOP_H - 1))

        title = get_font_px(_TITLE_PX, "semibold").render(
            "Wyniki sesji — Feature Hunter", True, colors.TEXT
        )
        surface.blit(
            title, (_W // 2 - title.get_width() // 2, _TOP_H // 2 - title.get_height() // 2)
        )

        total_rounds = len(self._round_results)
        mean_acc = (
            sum(r[0] / r[1] for r in self._round_results) / total_rounds
            if total_rounds > 0
            else 0.0
        )
        score_col = (
            colors.DONE
            if self._session_score >= 300
            else (colors.PUZZLE if self._session_score >= 150 else colors.ERROR)
        )
        score_surf = get_font_px(_SCORE_PX, "semibold").render(
            str(self._session_score), True, score_col
        )
        surface.blit(score_surf, (_W // 2 - score_surf.get_width() // 2, 70))
        pts_surf = get_font_px(_UNIT_PX).render("punktów", True, colors.TEXT_3)
        surface.blit(pts_surf, (_W // 2 - pts_surf.get_width() // 2, 120))

        # Round table
        for x, header in zip(_COLS, ("Runda", "Poprawne", "Punkty")):
            draw_eyebrow(surface, (x, 160), header)
        font = get_font_px(_ROW_PX)
        for i, (correct, total, score) in enumerate(self._round_results):
            y = 182 + i * 22
            cells = (
                (str(i + 1), colors.TEXT_2),
                (f"{correct}/{total}", self._result_color(correct, total)),
                (f"{score} pkt", colors.TEXT_2),
            )
            for x, (text, col) in zip(_COLS, cells):
                surface.blit(font.render(text, True, col), (x, y))

        # Bar chart
        if self._chart_surf:
            surface.blit(self._chart_surf, (_W // 2 - 300, 296))

        # Educational message
        msg = _MSG_GREEN if mean_acc >= 0.80 else (_MSG_ORANGE if mean_acc >= 0.60 else _MSG_RED)
        msg_font = get_font_px(_MSG_PX)
        y = 516
        for line in wrap_text(msg, msg_font, _MSG_W):
            line_surf = msg_font.render(line, True, colors.TEXT_2)
            surface.blit(line_surf, (_W // 2 - line_surf.get_width() // 2, y))
            y += msg_font.get_linesize()

        draw_button(surface, self._replay_rect().topleft, _REPLAY_LABEL, "primary")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
