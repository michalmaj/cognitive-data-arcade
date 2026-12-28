from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.classifier_battle.phase_draw import (
    ENTER_KEYS,
    TOTAL_ROUNDS,
    round_title,
)
from cognitive_data_arcade.games.classifier_battle.scenarios import Scenario
from cognitive_data_arcade.games.classifier_battle.widgets import (
    draw_line,
    draw_points,
    inset_rect,
)
from cognitive_data_arcade.ui.lab_panel import draw_card, draw_key_value, draw_stat_row
from cognitive_data_arcade.ui.round_bar import (
    CARD,
    COLUMN,
    button_row,
    draw_paragraph,
    draw_round_bar,
)
from cognitive_data_arcade.ui.widgets import draw_button, draw_mark

CLF_NAMES = {
    "liniowy": "Liniowy",
    "knn": "KNN",
    "drzewo": "Drzewo",
}

_PAD = 16
_X = COLUMN.x + _PAD
_RIGHT = COLUMN.right - _PAD
_TEXT_W = COLUMN.w - 2 * _PAD
_ROW_STEP = 38
_BAR_GAP = 22  # from a row's top to its bar
_BAR_H = 4
_CARD_RADIUS = 12
_MARK = 20
_VERDICT_PX = 17


@dataclass
class RoundDisplay:
    scenario: Scenario
    player_acc: float
    clf_accs: dict[str, float]
    score: int
    polyline_norm: list[tuple[float, float]]
    X: np.ndarray
    y: np.ndarray


def verdict(player_acc: float, clf_accs: dict[str, float]) -> tuple[str, colors.RGB, bool]:
    """The round's verdict text, its colour and whether it gets a check."""
    best = max(clf_accs.values()) if clf_accs else 0.5
    if player_acc >= best:
        return "Wygrana!", colors.DONE, True
    if player_acc >= best - 0.05:
        return "Prawie!", colors.PUZZLE, False
    return "Algorytm był lepszy", colors.ERROR, False


class PhaseRoundResultScene(Scene):
    def __init__(
        self,
        display: RoundDisplay,
        round_idx: int = 0,
        session_seed: int = 0,
        session_score: int = 0,
        round_results: list[dict] | None = None,
    ) -> None:
        self._display = display
        self._round_idx = round_idx
        self._session_seed = session_seed
        self._session_score = session_score
        self._round_results = round_results if round_results is not None else []
        self._done = False
        self._next: Scene | None = None
        self._verdict = verdict(display.player_acc, display.clf_accs)

    def _is_last(self) -> bool:
        return self._round_idx >= TOTAL_ROUNDS - 1

    def _label(self) -> str:
        return "Podsumowanie" if self._is_last() else "Następna runda"

    def next_rect(self) -> pygame.Rect:
        return button_row([(self._label(), "Enter")], _RIGHT, COLUMN.bottom - _PAD - 44)[0]

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key in ENTER_KEYS:
            self._advance()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.next_rect().collidepoint(event.pos):
                self._advance()

    def _advance(self) -> None:
        if self._is_last():
            from cognitive_data_arcade.games.classifier_battle.phase_session_result import (
                PhaseSessionResultScene,
            )

            self._next = PhaseSessionResultScene(
                session_score=self._session_score,
                round_results=self._round_results,
            )
        else:
            from cognitive_data_arcade.games.classifier_battle.phase_draw import PhaseDrawScene
            from cognitive_data_arcade.games.classifier_battle.scenarios import SCENARIOS

            next_idx = self._round_idx + 1
            self._next = PhaseDrawScene(
                scenario=SCENARIOS[next_idx],
                round_idx=next_idx,
                session_seed=self._session_seed,
                session_score=self._session_score,
                round_results=self._round_results,
            )
        self._done = True

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        d = self._display
        surface.fill(colors.CANVAS)
        draw_round_bar(
            surface,
            f"{round_title(self._round_idx, d.scenario)} — wynik",
            self._round_idx,
            TOTAL_ROUNDS,
            self._session_score,
        )
        self._draw_replay(surface, d)
        self._draw_column(surface, d)

    def _draw_replay(self, surface: pygame.Surface, d: RoundDisplay) -> None:
        """The round's canvas again, at the same place and scale, with the mistakes crossed."""
        pygame.draw.rect(surface, colors.SURFACE, CARD, border_radius=_CARD_RADIUS)
        pygame.draw.rect(surface, colors.LINE, CARD, 1, border_radius=_CARD_RADIUS)
        plot = inset_rect(CARD)
        if d.polyline_norm:
            from cognitive_data_arcade.games.classifier_battle.classifier import predict_labels

            misclassified = predict_labels(d.polyline_norm, d.X, d.y) != d.y
        else:
            misclassified = np.zeros(len(d.X), dtype=bool)
        line = [
            (round(plot.x + nx * plot.w), round(plot.y + ny * plot.h)) for nx, ny in d.polyline_norm
        ]
        draw_line(surface, line)
        draw_points(surface, plot, d.X, d.y, misclassified)

    def _draw_column(self, surface: pygame.Surface, d: RoundDisplay) -> None:
        y = draw_card(surface, COLUMN, "Dokładność")
        rows = [("Ty", d.player_acc, colors.ACCENT_LIGHT)] + [
            (CLF_NAMES[k], v, colors.TEXT_3) for k, v in d.clf_accs.items()
        ]
        for name, acc, bar in rows:
            draw_stat_row(surface, _X, _RIGHT, y, name, f"{acc:.0%}")
            track = pygame.Rect(_X, y + _BAR_GAP, _TEXT_W, _BAR_H)
            pygame.draw.rect(surface, colors.SURFACE_2, track, border_radius=2)
            fill = track.copy()
            fill.w = round(track.w * max(0.0, min(1.0, acc)))
            pygame.draw.rect(surface, bar, fill, border_radius=2)
            y += _ROW_STEP

        text, color, ok = self._verdict
        y += 8
        draw_mark(surface, pygame.Rect(_X, y, _MARK, _MARK), ok)
        font = get_font_px(_VERDICT_PX, "semibold")
        surface.blit(font.render(text, True, color), (_X + _MARK + 8, y))
        y += _MARK + 12
        y = draw_key_value(surface, (_X, y), f"+{d.score} pkt").bottom + 12
        draw_paragraph(surface, d.scenario.insight_pl, (_X, y), _TEXT_W)

        draw_button(surface, self.next_rect().topleft, self._label(), "primary", keycap="Enter")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
