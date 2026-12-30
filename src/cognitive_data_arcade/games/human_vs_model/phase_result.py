from __future__ import annotations

import random

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.human_vs_model.session import TOTAL_ROUNDS, RoundRecord
from cognitive_data_arcade.ui.lab_panel import EYEBROW_GAP, draw_card, draw_key_value
from cognitive_data_arcade.ui.round_bar import (
    CARD,
    COLUMN,
    Column,
    button_row,
    draw_column_marks,
    draw_paragraph,
    draw_round_bar,
    draw_table,
)
from cognitive_data_arcade.ui.widgets import draw_button, draw_eyebrow, draw_stars

TITLE = "Human vs Model — wyniki sesji"
MAX_SCORE = 270

_AHA_INSIGHTS = [
    "AI najczęściej myli się na negacji — „nie był zły” to dla modelu chaos.",
    "Detekcja tekstu AI jest trudna nawet dla modeli — formalizm to nie dowód.",
    "Uzupełnianie zdań ujawnia, że AI wybiera „bezpieczne” zakończenia, nie naturalne.",
]
# Enter finishes the session; Space does not, so the Space that ended the last round
# cannot also end the session.
_FINISH_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)

_PAD = 16
_X = COLUMN.x + _PAD
_RIGHT = COLUMN.right - _PAD
_CARD_X = CARD.x + _PAD
_BUTTON_H = 44
_BUTTON_GAP = 10
_SECTION_GAP = 24
_STAT_GAP = 12
_STAT_PX = 15
_STAR_SIZE = 20
_COLUMNS = (
    Column("Runda", 64, "left"),
    Column("Zadanie", 200, "left"),
    Column("Ty", 56, "left"),
    Column("AI", 56, "left"),
    Column("Pkt", 56, "right"),
)
_PLAYER_COL = 2
_AI_COL = 3
_POINTS_COL = 4


def _stars(score: int) -> int:
    """Stars earned for a session: 3 from 200 points, 2 from 120, else 1."""
    if score >= 200:
        return 3
    if score >= 120:
        return 2
    return 1


class PhaseResultScene(Scene):
    def __init__(
        self,
        session_score: int,
        beat_ai_count: int,
        pm=None,
        strings=None,
        *,
        records: list[RoundRecord] | None = None,
    ) -> None:
        self._session_score = session_score
        self._beat_ai_count = beat_ai_count
        self._pm = pm
        self._strings = strings
        self._records: list[RoundRecord] = list(records) if records is not None else []
        self._done = False
        self._next: Scene | None = None
        self._aha = random.choice(_AHA_INSIGHTS)
        self._stars = _stars(session_score)

    # --- events ---------------------------------------------------------------

    def _button_rects(self) -> tuple[pygame.Rect, pygame.Rect]:
        """ "Zagraj ponownie" above "Zakończ", at the bottom of the column."""
        finish_y = COLUMN.bottom - _PAD - _BUTTON_H
        finish = button_row([("Zakończ", "Enter")], _RIGHT, finish_y)[0]
        replay_y = finish_y - _BUTTON_H - _BUTTON_GAP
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
        from cognitive_data_arcade.games.human_vs_model.session import start_session

        self._next = start_session()
        self._done = True

    def _finish(self) -> None:
        """End the session: the shared summary with points and badges comes next."""
        self._next = self._build_next_scene() if self._pm is not None else None
        self._done = True

    def _build_next_scene(self) -> Scene:
        from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        ap = min(100, self._session_score // 3)
        session = SessionResult(
            task_name="human_vs_model",
            participant_id=self._pm.load().device_uuid,
            session_id="hvm_session",
            total_trials=8,
            correct_trials=min(8, self._beat_ai_count),
            avg_reaction_time_ms=0.0,
            min_reaction_time_ms=0.0,
            max_reaction_time_ms=0.0,
            arcade_points_earned=ap,
            science_points_earned=0,
        )
        profile_before = self._pm.load()
        badge_engine = BadgeEngine()
        new_badge_ids = badge_engine.evaluate(session, profile_before)
        self._pm.add_ap(ap)
        for bid in new_badge_ids:
            self._pm.award_badge(bid)
        profile_after = self._pm.load()
        return SessionSummaryScene(
            session=session,
            new_badge_ids=new_badge_ids,
            profile_before=profile_before,
            profile_after=profile_after,
            strings=self._strings,
            profile_manager=self._pm,
        )

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    # --- draw -----------------------------------------------------------------

    def _rows(self) -> list[tuple[str, ...]]:
        return [(str(i + 1), r.task, "", "", str(r.points)) for i, r in enumerate(self._records)]

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_round_bar(
            surface, TITLE, TOTAL_ROUNDS - 1, TOTAL_ROUNDS, self._session_score, finished=True
        )
        self._draw_card(surface)
        self._draw_column(surface)

    def _draw_card(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, CARD, "Runda po rundzie")
        draw_table(surface, (_CARD_X, y), _COLUMNS, self._rows(), key_col=_POINTS_COL)
        player = [r.player_ok for r in self._records]
        model = [r.ai_ok for r in self._records]
        draw_column_marks(surface, (_CARD_X, y), _COLUMNS, _PLAYER_COL, player)
        draw_column_marks(surface, (_CARD_X, y), _COLUMNS, _AI_COL, model)

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, COLUMN, "Wynik sesji")
        value = draw_key_value(surface, (_X, y), f"{self._session_score} / {MAX_SCORE} pkt")
        star_y = value.centery - _STAR_SIZE // 2
        draw_stars(surface, (value.right + 12, star_y), self._stars, size=_STAR_SIZE)
        y = value.bottom + _STAT_GAP
        beat = get_font_px(_STAT_PX).render(
            f"Pokonane AI: {self._beat_ai_count}", True, colors.TEXT
        )
        y = surface.blit(beat, (_X, y)).bottom + _SECTION_GAP
        draw_eyebrow(surface, (_X, y), "Wniosek")
        y += EYEBROW_GAP
        draw_paragraph(surface, self._aha, (_X, y), _RIGHT - _X)

        replay, finish = self._button_rects()
        draw_button(surface, replay.topleft, "Zagraj ponownie", "secondary")
        draw_button(surface, finish.topleft, "Zakończ", "primary", keycap="Enter")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
