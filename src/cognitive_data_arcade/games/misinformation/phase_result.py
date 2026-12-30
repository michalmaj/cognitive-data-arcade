"""The Misinformation session result: the act table, the total with stars, the insight."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.misinformation.session import (
    MAX_POINTS,
    TOTAL_ROUNDS,
    ActRecord,
    network_label,
)
from cognitive_data_arcade.ui.lab_panel import EYEBROW_GAP, draw_card, draw_key_value
from cognitive_data_arcade.ui.round_bar import (
    CARD,
    COLUMN,
    TABLE_ROW_H,
    Column,
    button_row,
    draw_paragraph,
    draw_round_bar,
    draw_table,
)
from cognitive_data_arcade.ui.widgets import BUTTON_H, draw_button, draw_eyebrow, draw_stars

TITLE = "Misinformation Spread — wyniki sesji"

_AHA_LOW = (
    "Sieć bezskalowa z super-hubem jest prawie nie do obronienia. "
    "Zanim zaczęła się runda fact-checkera, hub dotarł już do prawie połowy sieci."
)
_AHA_MID = (
    "Widzisz rosnącą asymetrię? W rundzie 3 spreader miał przewagę — "
    "hub jako pierwszy zarażony to przewaga nie do nadrobienia."
)
_AHA_HIGH = (
    "Świetna robota jako fact-checker! Zauważ, że w rundzie 3 było trudniej "
    "niż w rundzie 1. To efekt huba."
)
# Enter finishes the session; Space does not, so the Space that passed the last act result
# cannot also end the session.
_FINISH_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)

_PAD = 16
_X = COLUMN.x + _PAD
_RIGHT = COLUMN.right - _PAD
_CARD_X = CARD.x + _PAD
_BUTTON_GAP = 10
_SECTION_GAP = 24
_STAR_SIZE = 20
_CAPTION_PX = 13
_COLUMNS = (
    Column("Runda", 52, "left"),
    Column("Sieć", 120, "left"),
    Column("Zarażone", 80, "right"),
    Column("Klik.", 44, "right"),
    Column("Ochronieni", 88, "right"),
    Column("Klik.", 44, "right"),
    Column("Pkt", 48, "right"),
)
_POINTS_COL = 6


def stars_for(total: int) -> int:
    """Stars earned for a session: 3 from 480 points, 2 from 300, else 1."""
    if total >= 480:
        return 3
    if total >= 300:
        return 2
    return 1


def insight_for(records: list[ActRecord]) -> str:
    """The insight, chosen by the round-3 fact-checker share: under 40, up to 70, above."""
    last = next(
        (r for r in records if r.round_idx == TOTAL_ROUNDS - 1 and r.act == "factchecker"),
        None,
    )
    percent = last.percent if last is not None else 0
    if percent < 40:
        return _AHA_LOW
    if percent <= 70:
        return _AHA_MID
    return _AHA_HIGH


class PhaseResultScene(Scene):
    def __init__(self, records: list[ActRecord], pm=None, strings=None) -> None:
        self._records = list(records)
        self._pm = pm
        self._strings = strings
        self._total = sum(r.points for r in self._records)
        self._stars = stars_for(self._total)
        self._aha = insight_for(self._records)
        self._done = False
        self._next: Scene | None = None

    # --- events ---------------------------------------------------------------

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
        from cognitive_data_arcade.games.misinformation.session import start_session

        self._next = start_session()
        self._done = True

    def _finish(self) -> None:
        """End the session: the shared summary with points and badges comes next."""
        self._next = self._build_next_scene() if self._pm is not None else None
        self._done = True

    def _build_next_scene(self) -> Scene:
        from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        ap = min(100, self._total // 7)
        checks = [r for r in self._records if r.act == "factchecker"]
        n_pairs = max(1, len(self._records) // 2)
        correct = sum(1 for r in checks if r.points > 50)
        session = SessionResult(
            task_name="misinformation_spread",
            participant_id=self._pm.load().device_uuid,
            session_id="misinfo_session",
            total_trials=n_pairs,
            correct_trials=min(correct, n_pairs),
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
        rows: list[tuple[str, ...]] = []
        for round_idx in range(TOTAL_ROUNDS):
            acts = {r.act: r for r in self._records if r.round_idx == round_idx}
            spread, check = acts.get("spreader"), acts.get("factchecker")
            points = sum(r.points for r in acts.values())
            rows.append(
                (
                    str(round_idx + 1),
                    network_label(round_idx),
                    f"{spread.percent}%" if spread else "—",
                    str(spread.clicks) if spread else "—",
                    f"{check.percent}%" if check else "—",
                    str(check.clicks) if check else "—",
                    str(points),
                )
            )
        return rows

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_round_bar(surface, TITLE, TOTAL_ROUNDS - 1, TOTAL_ROUNDS, self._total, finished=True)
        self._draw_card(surface)
        self._draw_column(surface)

    def _draw_card(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, CARD, "Runda po rundzie")
        rows = self._rows()
        draw_table(surface, (_CARD_X, y), _COLUMNS, rows, key_col=_POINTS_COL)
        y += TABLE_ROW_H * (len(rows) + 1) + 12
        caption = (
            "Zarażone — akt spreadera, Ochronieni — akt fact-checkera. "
            "Klik. — liczba kliknięć w danym akcie."
        )
        draw_paragraph(
            surface, caption, (_CARD_X, y), CARD.w - 2 * _PAD, px=_CAPTION_PX, color=colors.TEXT_3
        )

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, COLUMN, "Wynik sesji")
        value = draw_key_value(surface, (_X, y), f"{self._total} / {MAX_POINTS} pkt")
        star_y = value.centery - _STAR_SIZE // 2
        draw_stars(surface, (value.right + 12, star_y), self._stars, size=_STAR_SIZE)
        y = value.bottom + _SECTION_GAP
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
