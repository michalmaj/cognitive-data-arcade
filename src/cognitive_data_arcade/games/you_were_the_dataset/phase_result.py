"""Stage 4: the whole profile in one table, its synthesis and the takeaway."""

from __future__ import annotations

from collections.abc import Callable

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.you_were_the_dataset.game_state import GameState, ProfileData
from cognitive_data_arcade.games.you_were_the_dataset.look import decimal, draw_stage_bar
from cognitive_data_arcade.games.you_were_the_dataset.phase_profile import signed_ms
from cognitive_data_arcade.ui.lab_panel import EYEBROW_GAP, draw_card
from cognitive_data_arcade.ui.round_bar import (
    CARD,
    COLUMN,
    Column,
    button_row,
    draw_paragraph,
    draw_table,
)
from cognitive_data_arcade.ui.widgets import BUTTON_H, draw_button, draw_eyebrow

_AHA = (
    "Grasz dwie role naraz: naukowca i uczestnika. Każde kliknięcie było danymi. "
    "Dane to ślad Twojego zachowania."
)
_SOURCE = (
    "Każdą liczbę policzono z plików CSV, które zapisały Twoje gry: Reaction Time Lab, "
    "Stroop, Flanker, Go/No-Go i N-back."
)
_SYNTHETIC_NOTE = "Dane syntetyczne: to przykładowy profil, nie Twoje sesje."
_NO_PROFILE = "Profil syntetyczny — zagraj własne sesje, żeby zobaczyć prawdziwe dane."
# Enter finishes the session; Space does not, so the Space that passed the connection
# cannot also end the session.
_FINISH_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)

_PAD = 16
_CARD_X = CARD.x + _PAD
_CARD_W = CARD.w - 2 * _PAD
_X = COLUMN.x + _PAD
_RIGHT = COLUMN.right - _PAD
_W = _RIGHT - _X
_BUTTON_GAP = 10
_SECTION_GAP = 28
_TEXT_PX = 16
_COLUMNS = (Column("Miara", 400, "left"), Column("Wynik", _CARD_W - 400 - 16, "right"))


def synthesis_for(p: ProfileData | None) -> str:
    """One sentence that sums the profile up."""
    if p is None:
        return _NO_PROFILE
    if p.rt_median_ms < 280 and p.nback_max_level >= 2:
        return "Szybkość i skupienie — profil eksperta uwagi."
    if p.gono_false_alarm_rate > 0.25:
        return "Słaba inhibicja — impulsywność pod presją."
    if p.stroop_effect_ms > 100:
        return "Wysoki efekt Stroopa — wolna kontrola interferencji."
    return "Zrównoważone zdolności poznawcze."


def profile_rows(p: ProfileData) -> list[tuple[str, str]]:
    """The five measures as (name, value) table rows."""
    return [
        ("Czas reakcji bazowy", f"{p.rt_median_ms:.0f} ms"),
        ("Efekt Stroopa", signed_ms(p.stroop_effect_ms)),
        ("Efekt Flankera", signed_ms(p.flanker_effect_ms)),
        ("Inhibicja (odsetek fałszywych alarmów)", f"{decimal(p.gono_false_alarm_rate * 100)}%"),
        ("Pamięć robocza (N-back)", f"N = {p.nback_max_level}"),
    ]


class PhaseResultScene(Scene):
    def __init__(
        self,
        state: GameState,
        pm=None,
        strings=None,
        restart: Callable[[], Scene] | None = None,
    ) -> None:
        self._state = state
        self._pm = pm
        self._strings = strings
        self._restart = restart  # the game's first phase, for "Zagraj ponownie"
        self._done = False
        self._next: Scene | None = None
        self._synthesis = synthesis_for(state.profile)

    def _button_rects(self) -> tuple[pygame.Rect, pygame.Rect]:
        """ "Zagraj ponownie" above "Zakończ", at the bottom of the column."""
        finish_y = COLUMN.bottom - _PAD - BUTTON_H
        finish = button_row([("Zakończ", "Enter")], _RIGHT, finish_y)[0]
        replay_y = finish_y - BUTTON_H - _BUTTON_GAP
        replay = button_row([("Zagraj ponownie", None)], _RIGHT, replay_y)[0]
        return replay, finish

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if event.type == pygame.KEYDOWN and event.key in _FINISH_KEYS:
            self._finish()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            replay, finish = self._button_rects()
            if finish.collidepoint(event.pos):
                self._finish()
            elif replay.collidepoint(event.pos):
                self._replay()

    def _replay(self) -> None:
        if self._restart is None:
            return
        self._next = self._restart()
        self._done = True

    def _finish(self) -> None:
        """End the session: the shared summary with points and badges comes next."""
        self._next = self._build_next_scene() if self._pm is not None else None
        self._done = True

    def _build_next_scene(self) -> Scene:
        from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        p = self._state.profile
        if p is None:
            ap = 50
        elif p.is_synthetic:
            ap = 75
        else:
            ap = 100
        session = SessionResult(
            task_name="you_were_the_dataset",
            participant_id=self._pm.load().device_uuid,
            session_id="ytd_session",
            total_trials=5,
            correct_trials=5 if p is not None else 0,
            avg_reaction_time_ms=p.rt_median_ms if p is not None else 0.0,
            min_reaction_time_ms=0.0,
            max_reaction_time_ms=0.0,
            arcade_points_earned=ap,
            science_points_earned=0,
        )
        profile_before = self._pm.load()
        new_badge_ids = BadgeEngine().evaluate(session, profile_before)
        self._pm.add_ap(ap)
        for bid in new_badge_ids:
            self._pm.award_badge(bid)
        return SessionSummaryScene(
            session=session,
            new_badge_ids=new_badge_ids,
            profile_before=profile_before,
            profile_after=self._pm.load(),
            strings=self._strings,
            profile_manager=self._pm,
        )

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_stage_bar(surface, 4)
        self._draw_card(surface)
        self._draw_column(surface)

    def _draw_card(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, CARD, "Twój kognitywny profil")
        p = self._state.profile
        if p is not None:
            y = draw_table(surface, (_CARD_X, y), _COLUMNS, profile_rows(p)).bottom + 12
            if p.is_synthetic:
                y = draw_paragraph(
                    surface, _SYNTHETIC_NOTE, (_CARD_X, y), _CARD_W, px=13, color=colors.TEXT_3
                )
        else:
            y = draw_paragraph(surface, _NO_PROFILE, (_CARD_X, y), _CARD_W, px=_TEXT_PX)
        y += _SECTION_GAP
        draw_eyebrow(surface, (_CARD_X, y), "Wniosek")
        draw_paragraph(
            surface, _AHA, (_CARD_X, y + EYEBROW_GAP), _CARD_W, px=_TEXT_PX, color=colors.TEXT
        )

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, COLUMN, "Synteza")
        y = draw_paragraph(surface, self._synthesis, (_X, y), _W, px=_TEXT_PX, color=colors.TEXT)
        y += _SECTION_GAP
        draw_eyebrow(surface, (_X, y), "Skąd te liczby")
        draw_paragraph(surface, _SOURCE, (_X, y + EYEBROW_GAP), _W)
        replay, finish = self._button_rects()
        draw_button(surface, replay.topleft, "Zagraj ponownie", "secondary")
        draw_button(surface, finish.topleft, "Zakończ", "primary", keycap="Enter")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
