"""The domain picker: choose the project, then "Zatwierdź"."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.architects_trial.domain_data import DOMAIN_DATA
from cognitive_data_arcade.games.architects_trial.game_state import GameState
from cognitive_data_arcade.games.architects_trial.look import (
    CARD_W,
    CARD_X,
    COL_W,
    DOMAINS,
    SECTION_GAP,
    X,
    column_button_rect,
    draw_choice,
    draw_column_button,
    draw_picker_bar,
    text,
)
from cognitive_data_arcade.ui.lab_panel import EYEBROW_GAP, draw_card
from cognitive_data_arcade.ui.round_bar import CARD, COLUMN, draw_paragraph
from cognitive_data_arcade.ui.widgets import draw_eyebrow

_QUESTION = "Jaki system AI budujesz dla instytucji publicznej?"
_HOW = (
    "Podejmiesz trzy decyzje projektowe: dane, model i miarę sukcesu. Potem zobaczysz "
    "ich konsekwencje i staniesz przed trybunałem."
)
_HINT = "Kliknij projekt albo naciśnij 1, 2 lub 3, a potem zatwierdź."
_REPLAY = "Po sesji możesz zagrać ponownie i wybrać inną domenę."
_BUTTON = "Zatwierdź"
_TOP = CARD.y + 16 + EYEBROW_GAP + 40
_CARD_H = 112
_GAP = 12
NUM_KEYS = {
    pygame.K_1: 0,
    pygame.K_2: 1,
    pygame.K_3: 2,
    pygame.K_KP1: 0,
    pygame.K_KP2: 1,
    pygame.K_KP3: 2,
}
PREV_KEYS = (pygame.K_UP, pygame.K_LEFT, pygame.K_a)
NEXT_KEYS = (pygame.K_DOWN, pygame.K_RIGHT, pygame.K_d)
CONFIRM_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)


def step_choice(selected: int | None, key: int, count: int) -> int | None:
    """The choice after *key*: a number picks, an arrow steps (the first from none)."""
    if key in NUM_KEYS and NUM_KEYS[key] < count:
        return NUM_KEYS[key]
    if key in PREV_KEYS:
        return 0 if selected is None else max(0, selected - 1)
    if key in NEXT_KEYS:
        return 0 if selected is None else min(count - 1, selected + 1)
    return selected


def start_session() -> PhaseDomainPickerScene:
    """A new session: a fresh state at the domain picker."""
    return PhaseDomainPickerScene(GameState())


class PhaseDomainPickerScene(Scene):
    def __init__(self, state: GameState) -> None:
        self._state = state
        self._selected: int | None = None
        self._done = False
        self._next: Scene | None = None

    @staticmethod
    def _card_rect(i: int) -> pygame.Rect:
        return pygame.Rect(CARD_X, _TOP + i * (_CARD_H + _GAP), CARD_W, _CARD_H)

    @staticmethod
    def _button_rect() -> pygame.Rect:
        return column_button_rect(_BUTTON)

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i in range(len(DOMAINS)):
                if self._card_rect(i).collidepoint(event.pos):
                    self._selected = i
                    return
            if self._button_rect().collidepoint(event.pos):
                self._confirm()
        elif event.type == pygame.KEYDOWN:
            if event.key in CONFIRM_KEYS:
                self._confirm()
            else:
                self._selected = step_choice(self._selected, event.key, len(DOMAINS))

    def _confirm(self) -> None:
        if self._selected is not None:
            self._pick(self._selected)

    def _pick(self, idx: int) -> None:
        if self._done:
            return
        self._state.domain = DOMAINS[idx].key
        from cognitive_data_arcade.games.architects_trial.phase_act import PhaseActScene

        self._next = PhaseActScene(self._state, act_num=1)
        self._done = True

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_picker_bar(surface)
        y = draw_card(surface, CARD, "Wybierz projekt")
        text(surface, (CARD_X, y), _QUESTION, 18, weight="semibold")
        for i, domain in enumerate(DOMAINS):
            draw_choice(
                surface,
                self._card_rect(i),
                str(i + 1),
                domain.name,
                domain.description,
                selected=i == self._selected,
                note=DOMAIN_DATA[domain.key]["institution"],
            )
        self._draw_column(surface)

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, COLUMN, "Projekt")
        if self._selected is None:
            y = draw_paragraph(surface, _HINT, (X, y), COL_W, px=15)
        else:
            domain = DOMAINS[self._selected]
            y = text(surface, (X, y), domain.name, 20, weight="semibold") + 4
            y = draw_paragraph(surface, DOMAIN_DATA[domain.key]["title"], (X, y), COL_W, px=15)
        y += SECTION_GAP
        draw_eyebrow(surface, (X, y), "Przebieg")
        y = draw_paragraph(surface, _HOW, (X, y + EYEBROW_GAP), COL_W)
        draw_paragraph(surface, _REPLAY, (X, y + 12), COL_W, px=13, color=colors.TEXT_3)
        draw_column_button(surface, _BUTTON, enabled=self._selected is not None)

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
