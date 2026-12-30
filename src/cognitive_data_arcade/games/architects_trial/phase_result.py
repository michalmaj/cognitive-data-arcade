"""The session result: the project, the verdict, the criteria and the three decisions."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.architects_trial.domain_data import DOMAIN_DATA
from cognitive_data_arcade.games.architects_trial.game_state import GameState, compute_verdict
from cognitive_data_arcade.games.architects_trial.look import (
    ACT_NAMES,
    CARD_W,
    CARD_X,
    COL_W,
    DOMAIN_NAMES,
    PAD,
    RIGHT,
    SECTION_GAP,
    X,
    decision_label,
    draw_criteria,
    draw_session_bar,
    draw_verdict,
    text,
)
from cognitive_data_arcade.games.architects_trial.phase_tribunal import _AHA
from cognitive_data_arcade.ui.lab_panel import EYEBROW_GAP, draw_card, draw_stat_row
from cognitive_data_arcade.ui.round_bar import CARD, COLUMN, button_row, draw_paragraph
from cognitive_data_arcade.ui.widgets import BUTTON_H, draw_button, draw_eyebrow

_WORST_COMMENTS = {
    "fairness": "System wykazał nieproporcjonalny wpływ na grupy chronione.",
    "compliance": "Projekt nie spełnia pełnych wymagań regulacyjnych.",
    "effectiveness": "Skuteczność systemu pozostawia pole do poprawy.",
}
_REPLAY = "Każda domena ma inne pułapki. Zagraj ponownie i wybierz inną."
# Enter finishes the session; Space does not, so the Space that passed the verdict
# cannot also end the session.
_FINISH_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)
_BUTTON_GAP = 10
_DECISION_ROW = 28


class PhaseResultScene(Scene):
    def __init__(self, state: GameState, pm=None, strings=None) -> None:
        self._state = state
        self._pm = pm
        self._strings = strings
        self._verdict = compute_verdict(
            state.fairness_score, state.compliance_score, state.effectiveness_score
        )
        worst = min(
            [
                ("fairness", state.fairness_score),
                ("compliance", state.compliance_score),
                ("effectiveness", state.effectiveness_score),
            ],
            key=lambda x: x[1],
        )
        self._comment = _WORST_COMMENTS[worst[0]]
        self._done = False
        self._next: Scene | None = None

    def _button_rects(self) -> tuple[pygame.Rect, pygame.Rect]:
        """ "Zagraj ponownie" above "Zakończ", at the bottom of the column."""
        finish_y = COLUMN.bottom - PAD - BUTTON_H
        finish = button_row([("Zakończ", "Enter")], RIGHT, finish_y)[0]
        replay_y = finish_y - BUTTON_H - _BUTTON_GAP
        replay = button_row([("Zagraj ponownie", None)], RIGHT, replay_y)[0]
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
        """A new session at the domain picker, so another domain can be tried."""
        from cognitive_data_arcade.games.architects_trial.phase_domain_picker import (
            start_session,
        )

        self._next = start_session()
        self._done = True

    def _finish(self) -> None:
        """End the session: the shared summary with points and badges comes next."""
        self._next = self._build_next_scene() if self._pm is not None else None
        self._done = True

    def _build_next_scene(self) -> Scene:
        from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        state = self._state
        ap = min(
            100,
            (state.fairness_score + state.compliance_score + state.effectiveness_score) // 3,
        )
        session = SessionResult(
            task_name="architects_trial",
            participant_id=self._pm.load().device_uuid,
            session_id="trial_session",
            total_trials=1,
            correct_trials=1 if self._verdict == "ZATWIERDZONY" else 0,
            avg_reaction_time_ms=0.0,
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
        draw_session_bar(surface)
        self._draw_card(surface)
        self._draw_column(surface)

    def _draw_card(self, surface: pygame.Surface) -> None:
        state = self._state
        right = CARD_X + CARD_W
        y = draw_card(surface, CARD, "Projekt")
        name = DOMAIN_NAMES.get(state.domain, "")
        y = text(surface, (CARD_X, y), name, 20, weight="semibold") + 2
        data = DOMAIN_DATA.get(state.domain)
        if data is not None:
            sub = f"{data['title']} · {data['institution']}"
            y = text(surface, (CARD_X, y), sub, 14, colors.TEXT_3)
        y += SECTION_GAP
        draw_eyebrow(surface, (CARD_X, y), "Werdykt")
        y = draw_verdict(surface, (CARD_X, y + EYEBROW_GAP), self._verdict, 22) + 6
        y = draw_paragraph(surface, self._comment, (CARD_X, y), CARD_W, px=15) + SECTION_GAP
        draw_eyebrow(surface, (CARD_X, y), "Kryteria")
        y = draw_criteria(surface, CARD_X, right, y + EYEBROW_GAP, state) + SECTION_GAP - 14
        draw_eyebrow(surface, (CARD_X, y), "Twoje decyzje")
        y += EYEBROW_GAP
        for act, key in enumerate(state.decisions[:3], start=1):
            label = decision_label(state.domain, act, key)
            draw_stat_row(surface, CARD_X, right, y, ACT_NAMES[act - 1], label)
            y += _DECISION_ROW

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, COLUMN, "Wniosek")
        y = draw_paragraph(surface, _AHA, (X, y), COL_W, px=16, color=colors.TEXT) + 16
        draw_paragraph(surface, _REPLAY, (X, y), COL_W, px=14, color=colors.TEXT_3)
        replay, finish = self._button_rects()
        draw_button(surface, replay.topleft, "Zagraj ponownie", "secondary")
        draw_button(surface, finish.topleft, "Zakończ", "primary", keycap="Enter")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
