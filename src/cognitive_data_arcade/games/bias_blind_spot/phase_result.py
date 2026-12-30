"""The Bias Blind Spot session result: one section per act, the score, the insight."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.bias_blind_spot.game_state import (
    ACT1_CORRECT,
    CONSEQUENCE_TABLE,
    STARTING_ACC,
    STARTING_BIAS,
    GameState,
    stars_from_score,
)
from cognitive_data_arcade.games.bias_blind_spot.labels import (
    ACT_NAMES,
    ANSWER_LABELS,
    CRITERION_LABELS,
    TOTAL_ACTS,
)
from cognitive_data_arcade.games.bias_blind_spot.phase_regulator import METRICS
from cognitive_data_arcade.ui.lab_panel import EYEBROW_GAP, draw_card, draw_key_value
from cognitive_data_arcade.ui.round_bar import (
    CARD,
    COLUMN,
    button_row,
    draw_paragraph,
    draw_round_bar,
)
from cognitive_data_arcade.ui.widgets import (
    BUTTON_H,
    draw_button,
    draw_eyebrow,
    draw_mark,
    draw_stars,
)

TITLE = "Bias Blind Spot — wyniki sesji"
_AHA = (
    "Bias w AI nie pochodzi ze złej woli. Pochodzi z historii: algorytm nauczył się świata "
    "takiego, jakim był. Usunięcie chronionego atrybutu nie usuwa dyskryminacji, bo inne "
    "cechy niosą tę samą informację (proxy features). Sprawiedliwość ma wiele definicji — "
    "nie dają się spełnić naraz."
)
# Enter finishes the session; Space does not, so the Space that passed the regulator's
# result cannot also end the session.
_FINISH_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)

_PAD = 16
_X = COLUMN.x + _PAD
_RIGHT = COLUMN.right - _PAD
_CARD_X = CARD.x + _PAD
_CARD_RIGHT = CARD.right - _PAD
_BUTTON_GAP = 10
_SECTION_GAP = 24
_LINE_GAP = 8
_STAR_SIZE = 20
_MARK = 14


class PhaseResultScene(Scene):
    def __init__(self, state: GameState, pm=None, strings=None) -> None:
        self._state = state
        self._pm = pm
        self._strings = strings
        self._stars = stars_from_score(state.score_engineer)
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
        from cognitive_data_arcade.games.bias_blind_spot.phase_applicant import start_session

        self._next = start_session()
        self._done = True

    def _finish(self) -> None:
        """End the session: the shared summary with points and badges comes next."""
        self._next = self._build_next_scene() if self._pm is not None else None
        self._done = True

    def _build_next_scene(self) -> Scene:
        from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        score_engineer = self._state.score_engineer
        ap = min(100, score_engineer)
        session = SessionResult(
            task_name="bias_blind_spot",
            participant_id=self._pm.load().device_uuid,
            session_id="bias_session",
            total_trials=3,
            correct_trials=min(self._stars, 3),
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

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_round_bar(
            surface, TITLE, TOTAL_ACTS - 1, TOTAL_ACTS, self._state.score_engineer, finished=True
        )
        self._draw_card(surface)
        self._draw_column(surface)

    def _head(self, surface: pygame.Surface, y: int, act: int) -> int:
        head = get_font_px(15, "semibold").render(
            f"Akt {act} · {ACT_NAMES[act]}", True, colors.TEXT
        )
        return surface.blit(head, (_CARD_X, y)).bottom + _LINE_GAP

    def _line(self, surface: pygame.Surface, y: int, text: str, *, mark: bool | None = None) -> int:
        font = get_font_px(14)
        x = _CARD_X
        rendered = font.render(text, True, colors.TEXT_2 if mark is None else colors.TEXT)
        if mark is not None:
            top = y + (rendered.get_height() - _MARK) // 2
            draw_mark(surface, pygame.Rect(x, top, _MARK, _MARK), mark)
            x += _MARK + 10
        return surface.blit(rendered, (x, y)).bottom + 6

    def _draw_card(self, surface: pygame.Surface) -> None:
        state = self._state
        y = draw_card(surface, CARD, "Akt po akcie")

        y = self._head(surface, y, 1)
        answer = ANSWER_LABELS.get(state.act1_choice, "—")
        y = self._line(surface, y, f"Twoja odpowiedź: {answer}", mark=state.act1_correct)
        if not state.act1_correct:
            y = self._line(surface, y, f"Prawidłowa: {ANSWER_LABELS[ACT1_CORRECT].lower()}")
        y += _SECTION_GAP - 6

        y = self._head(surface, y, 2)
        bias = state.bias_rounds[-1] if state.bias_rounds else STARTING_BIAS
        acc = state.accuracy_rounds[-1] if state.accuracy_rounds else STARTING_ACC
        y = self._line(
            surface,
            y,
            f"Bias gap: {STARTING_BIAS:.0f} → {bias:.0f} pp · "
            f"Dokładność: {STARTING_ACC * 100:.0f}% → {acc * 100:.0f}%",
        )
        y = self._line(surface, y, f"Wynik inżyniera: {state.score_engineer} / 100")
        y += _SECTION_GAP - 6

        y = self._head(surface, y, 3)
        choice = state.regulator_choice
        y = self._line(surface, y, f"Kryterium: {CRITERION_LABELS.get(choice, '—')}")
        if choice in CONSEQUENCE_TABLE:
            row = CONSEQUENCE_TABLE[choice]
            for metric in METRICS:
                ok = bool(row[metric])
                status = "spełnione" if ok else "naruszone"
                y = self._line(surface, y, f"{CRITERION_LABELS[metric]} — {status}", mark=ok)
            self._line(surface, y, f"Dokładność modelu: {row['accuracy'] * 100:.0f}%")

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, COLUMN, "Wynik inżyniera")
        value = draw_key_value(surface, (_X, y), f"{self._state.score_engineer} / 100")
        star_y = value.centery - _STAR_SIZE // 2
        draw_stars(surface, (value.right + 12, star_y), self._stars, size=_STAR_SIZE)
        y = value.bottom + _SECTION_GAP
        draw_eyebrow(surface, (_X, y), "Wniosek")
        draw_paragraph(surface, _AHA, (_X, y + EYEBROW_GAP), _RIGHT - _X)

        replay, finish = self._button_rects()
        draw_button(surface, replay.topleft, "Zagraj ponownie", "secondary")
        draw_button(surface, finish.topleft, "Zakończ", "primary", keycap="Enter")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
