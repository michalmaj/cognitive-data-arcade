"""The result of one Recommendation Bubble act: its profile, its key value, one button."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.recommendation_bubble.game_state import (
    CATEGORIES,
    BubbleProfile,
    GameState,
    curated_profile,
    generate_slots,
    profile_from_clicks,
)
from cognitive_data_arcade.games.recommendation_bubble.look import (
    PAD,
    RIGHT,
    SECTION_GAP,
    TOP,
    TOTAL_ACTS,
    X,
    diversity_text,
    draw_act_bar,
    draw_profile_bars,
)
from cognitive_data_arcade.ui.lab_panel import draw_card, draw_key_value
from cognitive_data_arcade.ui.round_bar import CARD, COLUMN, button_row, draw_paragraph
from cognitive_data_arcade.ui.widgets import BUTTON_H, draw_button

_ADVANCE_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
_BARS_H = 5 * 56
_CARD_EYEBROWS = {
    1: "Profil Twoich kliknięć · akt 1",
    2: "Kolejka po kuracji · akt 2",
    3: "Kliknięcia w akcie algorytmu · akt 3",
}
_SENTENCES = {
    1: "To Twój profil. W akcie 3 algorytm będzie podsuwał treści według niego.",
    2: (
        "Punkty kuratora to różnorodność kolejki po zamianach. "
        "W akcie 3 różnorodność będzie ukryta."
    ),
    3: "Algorytm podsuwa to, co już było klikane, a każde kliknięcie wzmacnia ten wzór.",
}


def act_profile(state: GameState, act: int) -> BubbleProfile:
    """The profile an act left: the clicks, the curated queue or the algorithm's clicks."""
    if act == 1:
        return state.bubble
    if act == 2:
        slots = state.curator_slots or generate_slots(state.bubble, n=6, seed=1)
        return curated_profile(slots)
    cats = state.algo_clicked_cats
    if not cats:
        return {cat: 0.0 for cat in CATEGORIES}
    return profile_from_clicks({cat: cats.count(cat) for cat in CATEGORIES})


class PhaseActResultScene(Scene):
    def __init__(self, state: GameState, act: int) -> None:
        self._state = state
        self._act = act
        self._done = False
        self._next: Scene | None = None

    def _button_label(self) -> str:
        return "Podsumowanie" if self._act == TOTAL_ACTS else "Następny akt"

    def _button_rect(self) -> pygame.Rect:
        y = COLUMN.bottom - PAD - BUTTON_H
        return button_row([(self._button_label(), "Enter")], RIGHT, y)[0]

    def _advance(self) -> None:
        """Go on once: the next act, or the session result after act 3."""
        if self._done:
            return
        if self._act == 1:
            from cognitive_data_arcade.games.recommendation_bubble.phase_curator import (
                PhaseCuratorScene,
            )

            self._next = PhaseCuratorScene(self._state)
        elif self._act == 2:
            from cognitive_data_arcade.games.recommendation_bubble.phase_algo import (
                PhaseAlgoScene,
            )

            self._next = PhaseAlgoScene(self._state)
        else:
            from cognitive_data_arcade.games.recommendation_bubble.phase_result import (
                PhaseResultScene,
            )

            self._next = PhaseResultScene(self._state)
        self._done = True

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

    def _key_value(self) -> tuple[str, str]:
        """The act's key value as (eyebrow, value): a 4-digit engagement fits the column."""
        if self._act == 1:
            return "Różnorodność", diversity_text(self._state.diversity_act1)
        if self._act == 2:
            return "Punkty kuratora", f"{self._state.score_curator} pkt"
        return "Zaangażowanie", str(self._state.score_algo)

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_act_bar(surface, self._act, self._state.score_curator, " — wynik")
        draw_card(surface, CARD, _CARD_EYEBROWS[self._act])
        bars = pygame.Rect(CARD.x + PAD, TOP + 8, CARD.w - 2 * PAD, _BARS_H)
        draw_profile_bars(surface, bars, act_profile(self._state, self._act))

        eyebrow, value = self._key_value()
        y = draw_card(surface, COLUMN, eyebrow)
        y = draw_key_value(surface, (X, y), value).bottom + SECTION_GAP
        draw_paragraph(surface, _SENTENCES[self._act], (X, y), RIGHT - X)
        button = self._button_rect()
        draw_button(surface, button.topleft, self._button_label(), "primary", keycap="Enter")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
