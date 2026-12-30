"""The result of one Misinformation act: the final network, the goal, the points, one button."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.misinformation.networks import ROUNDS, NetworkConfig
from cognitive_data_arcade.games.misinformation.phase_act import (
    PAD,
    RIGHT,
    SECTION_GAP,
    PhaseActScene,
    X,
    bar_title,
    draw_network_card,
    session_points,
)
from cognitive_data_arcade.games.misinformation.session import TOTAL_ROUNDS, ActRecord
from cognitive_data_arcade.games.social_network.graph import Graph
from cognitive_data_arcade.ui.lab_panel import draw_card, draw_key_value, draw_stat_row
from cognitive_data_arcade.ui.round_bar import COLUMN, button_row, draw_paragraph, draw_round_bar
from cognitive_data_arcade.ui.widgets import BUTTON_H, draw_button, draw_mark

_ADVANCE_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
_VERDICT_PX = 16
_MARK = 18
_ROW_H = 28
_KEY_LABELS = {"spreader": "Zarażone", "factchecker": "Ochronieni"}
_LESSONS = {
    "spreader": "Każdy zarażony węzeł sam zaraża sąsiadów, więc kilka kliknięć uruchamia lawinę.",
    "factchecker": (
        "Sprostowany węzeł nie liczy się jako ochroniony: plotka już do niego dotarła. "
        "Liczą się węzły, do których nie dotarła wcale."
    ),
}


class PhaseActResultScene(Scene):
    def __init__(
        self,
        cfg: NetworkConfig,
        round_idx: int,
        act: str,
        records: list[ActRecord],
        graph: Graph,
    ) -> None:
        self._cfg = cfg
        self._round_idx = round_idx
        self._act = act
        self._records = list(records)
        self._graph = graph
        self._record = self._records[-1]
        self._done = False
        self._next: Scene | None = None

    # --- flow -----------------------------------------------------------------

    def _last_act(self) -> bool:
        return self._act == "factchecker" and self._round_idx == TOTAL_ROUNDS - 1

    def _button_label(self) -> str:
        if self._act == "spreader":
            return "Fact-checker"
        return "Podsumowanie" if self._last_act() else "Następna runda"

    def _button_rect(self) -> pygame.Rect:
        y = COLUMN.bottom - PAD - BUTTON_H
        return button_row([(self._button_label(), "Enter")], RIGHT, y)[0]

    def _advance(self) -> None:
        """Go on once: the fact-checker act, the next round or the session result."""
        if self._done:
            return
        if self._act == "spreader":
            self._next = PhaseActScene(self._cfg, self._round_idx, "factchecker", self._records)
        elif not self._last_act():
            nxt = self._round_idx + 1
            self._next = PhaseActScene(ROUNDS[nxt], nxt, "spreader", self._records)
        else:
            from cognitive_data_arcade.games.misinformation.phase_result import PhaseResultScene

            self._next = PhaseResultScene(self._records)
        self._done = True

    # --- scene ----------------------------------------------------------------

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if event.type == pygame.KEYDOWN and event.key in _ADVANCE_KEYS:
            self._advance()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._button_rect().collidepoint(event.pos):
                self._advance()

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_round_bar(
            surface,
            bar_title(self._round_idx, self._act, " — wynik"),
            self._round_idx,
            TOTAL_ROUNDS,
            session_points(self._records),
        )
        draw_network_card(surface, self._round_idx, self._act, self._graph)
        self._draw_column(surface)

    def _draw_column(self, surface: pygame.Surface) -> None:
        record = self._record
        y = draw_card(surface, COLUMN, "Wynik aktu")
        reached = record.bonus > 0
        verdict = "Cel osiągnięty" if reached else "Cel nieosiągnięty"
        text = get_font_px(_VERDICT_PX, "semibold").render(verdict, True, colors.TEXT)
        line_h = max(_MARK, text.get_height())
        draw_mark(surface, pygame.Rect(X, y + (line_h - _MARK) // 2, _MARK, _MARK), reached)
        surface.blit(text, (X + _MARK + 8, y + (line_h - text.get_height()) // 2))
        y += line_h + 12

        key = f"{_KEY_LABELS[record.act]}: {record.percent}%"
        y = draw_key_value(surface, (X, y), key).bottom + SECTION_GAP

        draw_stat_row(surface, X, RIGHT, y, "Wynik", f"{record.percent} pkt")
        y += _ROW_H
        if record.bonus:
            draw_stat_row(surface, X, RIGHT, y, "Bonus celu", f"+{record.bonus}")
            y += _ROW_H
        draw_stat_row(surface, X, RIGHT, y, "Kliknięcia", str(record.clicks))
        y += _ROW_H + SECTION_GAP

        draw_paragraph(surface, _LESSONS[record.act], (X, y), RIGHT - X)

        button = self._button_rect()
        draw_button(surface, button.topleft, self._button_label(), "primary", keycap="Enter")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
