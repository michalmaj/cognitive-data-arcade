"""The Recommendation Bubble session result: three profiles with D, the bubble, the insight."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.recommendation_bubble.game_state import GameState
from cognitive_data_arcade.games.recommendation_bubble.look import (
    CATEGORY_LABELS,
    PAD,
    RIGHT,
    ROLE_NAMES,
    TOP,
    TOTAL_ACTS,
    X,
    diversity_text,
    draw_profile_bars,
)
from cognitive_data_arcade.games.recommendation_bubble.phase_act_result import act_profile
from cognitive_data_arcade.ui.lab_panel import EYEBROW_GAP, draw_card, draw_key_value
from cognitive_data_arcade.ui.round_bar import (
    CARD,
    COLUMN,
    button_row,
    draw_paragraph,
    draw_round_bar,
)
from cognitive_data_arcade.ui.widgets import BUTTON_H, draw_button, draw_eyebrow, draw_stars

TITLE = "Recommendation Bubble — wyniki sesji"

_AHA_STRONG = (
    "Algorytm nie jest zły. Po prostu optymalizuje to, o co go prosisz. "
    "Kliknięcia mówiły: {label}. Algorytm dał więcej tego samego — bez złych zamiarów."
)
_AHA_WEAK = (
    "Algorytm podążył za Twoim profilem. Im bardziej zróżnicowany profil, "
    "tym bardziej zróżnicowane rekomendacje. Wynik algorytmu to efekt Twoich kliknięć."
)
_BUBBLES = (
    (
        0.35,
        "mocna",
        "W akcie 3 jedna kategoria zdominowała kliknięcia (D poniżej 35%). To komora echa.",
    ),
    (
        0.65,
        "umiarkowana",
        "Jedna kategoria przeważa, ale inne wciąż się pojawiają (D od 35% do 65%).",
    ),
    (2.0, "słaba", "Kliknięcia w akcie 3 pozostały zróżnicowane (D od 65%)."),
)
_D_NOTE = "D — różnorodność: 1 − udział największej kategorii."
# Enter finishes the session; Space does not, so the Space that passed the last act result
# cannot also end the session.
_FINISH_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)

_BUTTON_GAP = 10
_SECTION_GAP = 20
_STAR_SIZE = 20
_GROUP_HEAD_H = 26
_GROUP_BARS_H = 5 * 24
_GROUP_GAP = 18


def stars_for(score_curator: int) -> int:
    """Stars for a session, on the curator score: 3 from 65, 2 from 40, else 1."""
    if score_curator >= 65:
        return 3
    if score_curator >= 40:
        return 2
    return 1


def bubble_for(d3: float) -> tuple[str, str]:
    """The bubble's strength from the act-3 diversity, and what it means."""
    return next((word, meaning) for limit, word, meaning in _BUBBLES if d3 < limit)


def insight_for(state: GameState) -> str:
    profile = act_profile(state, TOTAL_ACTS)
    dominant = max(profile, key=lambda cat: profile[cat])
    if profile[dominant] >= 0.60:
        return _AHA_STRONG.format(label=CATEGORY_LABELS[dominant])
    return _AHA_WEAK


class PhaseResultScene(Scene):
    def __init__(self, state: GameState, pm=None, strings=None) -> None:
        self._state = state
        self._pm = pm
        self._strings = strings
        self._stars = stars_for(state.score_curator)
        self._aha = insight_for(state)
        word, self._bubble_meaning = bubble_for(state.diversity_act3)
        self._bubble_verdict = f"Bańka: {word}"
        self._done = False
        self._next: Scene | None = None

    # --- events ---------------------------------------------------------------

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
        from cognitive_data_arcade.games.recommendation_bubble.phase_user import start_session

        self._next = start_session()
        self._done = True

    def _finish(self) -> None:
        """End the session: the shared summary with points and badges comes next."""
        self._next = self._build_next_scene() if self._pm is not None else None
        self._done = True

    def _build_next_scene(self) -> Scene:
        from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        score_curator = self._state.score_curator
        ap = min(100, score_curator)
        session = SessionResult(
            task_name="recommendation_bubble",
            participant_id=self._pm.load().device_uuid,
            session_id="bubble_session",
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
            surface,
            TITLE,
            TOTAL_ACTS - 1,
            TOTAL_ACTS,
            self._state.score_curator,
            finished=True,
        )
        self._draw_card(surface)
        self._draw_column(surface)

    def _draw_card(self, surface: pygame.Surface) -> None:
        draw_card(surface, CARD, "Profil w każdym akcie")
        head_font = get_font_px(15, "semibold")
        d_font = get_font_px(14, "medium")
        diversities = (
            self._state.diversity_act1,
            self._state.diversity_act2,
            self._state.diversity_act3,
        )
        y = TOP
        x = CARD.x + PAD
        for act in range(1, TOTAL_ACTS + 1):
            head = head_font.render(f"Akt {act} · {ROLE_NAMES[act]}", True, colors.TEXT)
            surface.blit(head, (x, y))
            bars = pygame.Rect(x, y + _GROUP_HEAD_H, CARD.w - 2 * PAD, _GROUP_BARS_H)
            draw_profile_bars(surface, bars, act_profile(self._state, act))
            d = d_font.render(f"D = {diversity_text(diversities[act - 1])}", True, colors.TEXT)
            surface.blit(d, (x, bars.bottom + 4))
            y = bars.bottom + 4 + d.get_height() + _GROUP_GAP

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, COLUMN, "Wynik sesji")
        value = draw_key_value(surface, (X, y), f"{self._state.score_curator} pkt")
        star_y = value.centery - _STAR_SIZE // 2
        draw_stars(surface, (value.right + 12, star_y), self._stars, size=_STAR_SIZE)
        scores = (
            f"Kurator: {self._state.score_curator} pkt · Zaangażowanie: {self._state.score_algo}"
        )
        y = draw_paragraph(surface, scores, (X, value.bottom + 8), RIGHT - X, px=15)
        y += _SECTION_GAP

        verdict = get_font_px(16, "semibold").render(self._bubble_verdict, True, colors.TEXT)
        y = surface.blit(verdict, (X, y)).bottom + 4
        y = draw_paragraph(surface, self._bubble_meaning, (X, y), RIGHT - X) + _SECTION_GAP

        draw_eyebrow(surface, (X, y), "Wniosek")
        y = draw_paragraph(surface, self._aha, (X, y + EYEBROW_GAP), RIGHT - X) + 12
        draw_paragraph(surface, _D_NOTE, (X, y), RIGHT - X, px=13, color=colors.TEXT_3)

        replay, finish = self._button_rects()
        draw_button(surface, replay.topleft, "Zagraj ponownie", "secondary")
        draw_button(surface, finish.topleft, "Zakończ", "primary", keycap="Enter")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
