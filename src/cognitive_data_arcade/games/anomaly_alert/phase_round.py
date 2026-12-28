# src/cognitive_data_arcade/games/anomaly_alert/phase_round.py
from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.anomaly_alert.detector import Element, find_clicked_element
from cognitive_data_arcade.games.anomaly_alert.renderers import CHART_RENDERER, CHART_SIZE
from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS, Scenario
from cognitive_data_arcade.ui.lab_panel import EYEBROW_GAP, draw_card, draw_key_value, draw_stat_row
from cognitive_data_arcade.ui.round_bar import (
    CARD,
    COLUMN,
    FOOTER_Y,
    button_row,
    draw_round_bar,
)
from cognitive_data_arcade.ui.widgets import (
    draw_button,
    draw_eyebrow,
    draw_key_hints,
    draw_tooltip,
)

TOTAL_ROUNDS = len(SCENARIOS)
ENTER_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)
CHART_POS = (CARD.x + 8, CARD.y + 8)  # where every chart surface is blitted
BONUS_SECONDS = 45.0
HIT_POINTS = 20
FALSE_ALARM_POINTS = 5
TIME_BONUS = 10

_CARD_RADIUS = 12
_RING_R = 14
_PAD = 16
_X = COLUMN.x + _PAD
_RIGHT = COLUMN.right - _PAD
_SECTION_GAP = 24
_FOOTER = (("LPM", "zaznacz / odznacz"), ("PPM", "podpowiedź"))


def start_session(session_seed: int = 0) -> PhaseRoundScene:
    """Round 1 of a new session."""
    return PhaseRoundScene(SCENARIOS[0], 0, [], session_seed)


def round_title(round_idx: int, scenario: Scenario) -> str:
    return f"Runda {round_idx + 1} / {TOTAL_ROUNDS} · {scenario.name_pl}"


def clock_text(elapsed_s: float) -> str:
    """The round clock as "m:ss"."""
    secs = int(elapsed_s)
    return f"{secs // 60}:{secs % 60:02d}"


def draw_chart_card(surface: pygame.Surface, chart: pygame.Surface) -> None:
    """The chart card with the round's chart inside its border."""
    pygame.draw.rect(surface, colors.SURFACE, CARD, border_radius=_CARD_RADIUS)
    pygame.draw.rect(surface, colors.LINE, CARD, 1, border_radius=_CARD_RADIUS)
    surface.blit(chart, CHART_POS)


def element_center(el: Element) -> tuple[int, int]:
    """An element's centre on the screen."""
    return (
        int(el.x_px + el.w_px / 2) + CHART_POS[0],
        int(el.y_px + el.h_px / 2) + CHART_POS[1],
    )


def session_score(round_results: list[dict]) -> int:
    return sum(r["score"] for r in round_results)


class PhaseRoundScene(Scene):
    def __init__(
        self,
        scenario: Scenario,
        round_idx: int,
        round_results: list[dict],
        session_seed: int = 0,
    ) -> None:
        self._scenario = scenario
        self._round_idx = round_idx
        self._round_results = round_results
        self._seed = session_seed ^ round_idx ^ 0xAA20

        renderer = CHART_RENDERER[scenario.chart_type]
        self._chart_surf, self._elements = renderer(scenario, self._seed)

        self._selected: set[int] = set()
        self._elapsed: float = 0.0
        self._done = False
        self._next: Scene | None = None
        self._popup_visible = False
        self._popup_pos: tuple[int, int] = (0, 0)

    def confirm_rect(self) -> pygame.Rect:
        return button_row([("Zatwierdź", "Enter")], _RIGHT, COLUMN.bottom - _PAD - 44)[0]

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key in ENTER_KEYS:
            self._popup_visible = False
            self._confirm()
            return
        if event.type != pygame.MOUSEBUTTONDOWN:
            return

        if event.button == 3:
            if CARD.collidepoint(event.pos):
                self._popup_visible = not self._popup_visible
                self._popup_pos = event.pos
            return
        if event.button != 1:
            return
        if self._popup_visible:
            self._popup_visible = False  # the click only closes the hint
            return
        if self.confirm_rect().collidepoint(event.pos):
            self._confirm()
            return

        cx = event.pos[0] - CHART_POS[0]
        cy = event.pos[1] - CHART_POS[1]
        if 0 <= cx < CHART_SIZE[0] and 0 <= cy < CHART_SIZE[1]:
            idx = find_clicked_element(self._elements, (cx, cy))
            if idx is not None:
                self._selected ^= {idx}

    def _confirm(self) -> None:
        from cognitive_data_arcade.games.anomaly_alert.detector import compute_round_score
        from cognitive_data_arcade.games.anomaly_alert.phase_round_result import (
            PhaseRoundResultScene,
        )

        found = sum(1 for i in self._selected if self._elements[i].is_anomaly)
        false_alarms = sum(1 for i in self._selected if not self._elements[i].is_anomaly)
        time_bonus = TIME_BONUS if self._elapsed < BONUS_SECONDS else 0
        score = compute_round_score(found, false_alarms, time_bonus)

        result = {
            "round_idx": self._round_idx,
            "chart_type": self._scenario.chart_type,
            "scenario_name": self._scenario.name_pl,
            "found": found,
            "total_anomalies": self._scenario.n_anomalies,
            "false_alarms": false_alarms,
            "time_bonus": time_bonus,
            "score": score,
            "chart_surf": self._chart_surf,
            "elements": self._elements,
            "selected_idxs": frozenset(self._selected),
        }
        new_results = self._round_results + [result]

        self._next = PhaseRoundResultScene(
            result=result,
            round_idx=self._round_idx,
            round_results=new_results,
            session_seed=self._seed,
        )
        self._done = True

    def update(self, dt_ms: float = 0.0) -> None:
        self._elapsed += dt_ms / 1000.0

    def draw(self, surface: pygame.Surface) -> None:
        # Nothing here may depend on which elements are anomalies: the round hides them.
        surface.fill(colors.CANVAS)
        draw_round_bar(
            surface,
            round_title(self._round_idx, self._scenario),
            self._round_idx,
            TOTAL_ROUNDS,
            session_score(self._round_results),
        )
        draw_chart_card(surface, self._chart_surf)
        for i in self._selected:
            pygame.draw.circle(surface, colors.TEXT, element_center(self._elements[i]), _RING_R, 3)
        self._draw_column(surface)
        draw_key_hints(surface, (CARD.centerx, FOOTER_Y), _FOOTER)
        if self._popup_visible:
            draw_tooltip(surface, self._popup_pos, [self._scenario.name_pl, self._scenario.hint_pl])

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, COLUMN, "Zaznaczone")
        y = draw_key_value(surface, (_X, y), str(len(self._selected))).bottom + _SECTION_GAP

        draw_eyebrow(surface, (_X, y), "Czas")
        y += EYEBROW_GAP
        y = draw_key_value(surface, (_X, y), clock_text(self._elapsed)).bottom + 6
        font = get_font_px(14)
        if self._elapsed < BONUS_SECONDS:
            line = font.render(f"bonus +{TIME_BONUS} pkt do 0:45", True, colors.TEXT_2)
        else:
            line = font.render("bonus czasu minął", True, colors.TEXT_3)
        surface.blit(line, (_X, y))
        y += font.get_linesize() + _SECTION_GAP

        draw_eyebrow(surface, (_X, y), "Zasady")
        y += EYEBROW_GAP
        draw_stat_row(surface, _X, _RIGHT, y, "Trafienie", f"+{HIT_POINTS} pkt")
        draw_stat_row(surface, _X, _RIGHT, y + 28, "Fałszywy alarm", f"−{FALSE_ALARM_POINTS} pkt")

        draw_button(surface, self.confirm_rect().topleft, "Zatwierdź", "primary", keycap="Enter")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
