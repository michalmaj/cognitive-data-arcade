# src/cognitive_data_arcade/games/anomaly_alert/phase_round_result.py
from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.anomaly_alert.phase_round import (
    ENTER_KEYS,
    FALSE_ALARM_POINTS,
    HIT_POINTS,
    TOTAL_ROUNDS,
    draw_chart_card,
    element_center,
    round_title,
    session_score,
)
from cognitive_data_arcade.ui.lab_panel import draw_card, draw_key_value, draw_stat_row
from cognitive_data_arcade.ui.round_bar import (
    CARD,
    COLUMN,
    FOOTER_Y,
    button_row,
    draw_paragraph,
    draw_round_bar,
)
from cognitive_data_arcade.ui.widgets import draw_button

_PAD = 16
_X = COLUMN.x + _PAD
_RIGHT = COLUMN.right - _PAD
_TEXT_W = COLUMN.w - 2 * _PAD
_ROW_STEP = 28
_MARK_R = 15
_CROSS_HALF = 10
_LEGEND_PX = 13
_LEGEND_ICON = 16  # an icon's slot in the legend row
_LEGEND_GAP = 24


def _signed(value: int, sign: str) -> str:
    """Points with their sign, and a bare "0" for none (never "+0" or "−0")."""
    return f"{sign}{value}" if value else "0"


def _draw_hit(surface: pygame.Surface, center: tuple[int, int], radius: int = _MARK_R) -> None:
    pygame.draw.circle(surface, colors.DONE, center, radius, 3)


def _draw_miss(surface: pygame.Surface, center: tuple[int, int], radius: int = _MARK_R) -> None:
    pygame.draw.circle(surface, colors.ERROR, center, radius, 2)


def _draw_false_alarm(
    surface: pygame.Surface, center: tuple[int, int], half: int = _CROSS_HALF
) -> None:
    cx, cy = center
    pygame.draw.line(surface, colors.ERROR, (cx - half, cy - half), (cx + half, cy + half), 3)
    pygame.draw.line(surface, colors.ERROR, (cx + half, cy - half), (cx - half, cy + half), 3)


_LEGEND = (
    (_draw_hit, "trafiona anomalia"),
    (_draw_miss, "pominięta anomalia"),
    (_draw_false_alarm, "fałszywy alarm"),
)


class PhaseRoundResultScene(Scene):
    def __init__(
        self,
        result: dict,
        round_idx: int,
        round_results: list[dict],
        session_seed: int = 0,
    ) -> None:
        self._result = result
        self._round_idx = round_idx
        self._round_results = round_results
        self._session_seed = session_seed
        self._done = False
        self._next: Scene | None = None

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
        from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS

        next_idx = self._round_idx + 1
        if next_idx < len(SCENARIOS):
            from cognitive_data_arcade.games.anomaly_alert.phase_round import PhaseRoundScene

            self._next = PhaseRoundScene(
                scenario=SCENARIOS[next_idx],
                round_idx=next_idx,
                round_results=self._round_results,
                session_seed=self._session_seed,
            )
        else:
            from cognitive_data_arcade.games.anomaly_alert.phase_session_result import (
                PhaseSessionResultScene,
            )

            self._next = PhaseSessionResultScene(round_results=self._round_results)
        self._done = True

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS

        r = self._result
        scenario = SCENARIOS[self._round_idx]
        surface.fill(colors.CANVAS)
        draw_round_bar(
            surface,
            f"{round_title(self._round_idx, scenario)} — wynik",
            self._round_idx,
            TOTAL_ROUNDS,
            session_score(self._round_results),
        )
        draw_chart_card(surface, r["chart_surf"])
        self._draw_marks(surface)
        self._draw_legend(surface)
        self._draw_column(surface, scenario.insight_pl)

    def _draw_marks(self, surface: pygame.Surface) -> None:
        selected = self._result["selected_idxs"]
        for i, el in enumerate(self._result["elements"]):
            center = element_center(el)
            if el.is_anomaly:
                (_draw_hit if i in selected else _draw_miss)(surface, center)
            elif i in selected:
                _draw_false_alarm(surface, center)

    def _draw_legend(self, surface: pygame.Surface) -> None:
        font = get_font_px(_LEGEND_PX)
        x = CARD.x + 8
        for draw_icon, caption in _LEGEND:
            draw_icon(surface, (x + _LEGEND_ICON // 2, FOOTER_Y), _LEGEND_ICON // 2 - 1)
            text = font.render(caption, True, colors.TEXT_2)
            x += _LEGEND_ICON + 8
            surface.blit(text, (x, FOOTER_Y - text.get_height() // 2))
            x += text.get_width() + _LEGEND_GAP

    def _draw_column(self, surface: pygame.Surface, insight: str) -> None:
        r = self._result
        y = draw_card(surface, COLUMN, "Wynik rundy")
        rows = (
            (
                f"Trafione {r['found']} / {r['total_anomalies']}",
                _signed(r["found"] * HIT_POINTS, "+"),
            ),
            (
                f"Fałszywe alarmy {r['false_alarms']}",
                _signed(r["false_alarms"] * FALSE_ALARM_POINTS, "−"),
            ),
            ("Bonus czasu", _signed(r["time_bonus"], "+")),
        )
        for label, value in rows:
            draw_stat_row(surface, _X, _RIGHT, y, label, value)
            y += _ROW_STEP
        y = draw_key_value(surface, (_X, y + 8), f"{r['score']} pkt").bottom + 16
        draw_paragraph(surface, insight, (_X, y), _TEXT_W)

        draw_button(surface, self.next_rect().topleft, self._label(), "primary", keycap="Enter")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
