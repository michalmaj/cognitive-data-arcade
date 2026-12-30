"""Acts 1–3: one design decision each, selected and then confirmed."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.architects_trial.domain_data import DOMAIN_DATA
from cognitive_data_arcade.games.architects_trial.game_state import DecisionCard, GameState
from cognitive_data_arcade.games.architects_trial.look import (
    ACT_NAMES,
    CARD_W,
    CARD_X,
    COL_W,
    RIGHT,
    X,
    column_button_rect,
    decision_label,
    draw_act_bar,
    draw_choice,
    draw_column_button,
    text,
)
from cognitive_data_arcade.games.architects_trial.phase_domain_picker import (
    CONFIRM_KEYS,
    step_choice,
)
from cognitive_data_arcade.ui.lab_panel import EYEBROW_GAP, draw_card
from cognitive_data_arcade.ui.round_bar import CARD, COLUMN, draw_paragraph
from cognitive_data_arcade.ui.widgets import draw_eyebrow

_DECISION_ACTS = 3
_BUTTON = "Zatwierdź"
_LATER = "Skutki decyzji zobaczysz w akcie 4."
_TOP = CARD.y + 16 + EYEBROW_GAP + 44
_GAP = 12
_CARD_H = 124
_ROW_GAP = 16


class PhaseActScene(Scene):
    def __init__(self, state: GameState, act_num: int) -> None:
        assert 1 <= act_num <= _DECISION_ACTS
        self._state = state
        self._act_num = act_num
        self._cards: list[DecisionCard] = DOMAIN_DATA[state.domain][f"act{act_num}_cards"]
        self._question: str = DOMAIN_DATA[state.domain][f"act{act_num}_question"]
        self._selected: int | None = None
        self._done = False
        self._next: Scene | None = None

    def _card_rect(self, i: int) -> pygame.Rect:
        n = len(self._cards)
        h = min(_CARD_H, (CARD.bottom - 16 - _TOP - (n - 1) * _GAP) // n)
        return pygame.Rect(CARD_X, _TOP + i * (h + _GAP), CARD_W, h)

    @staticmethod
    def _button_rect() -> pygame.Rect:
        return column_button_rect(_BUTTON)

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i in range(len(self._cards)):
                if self._card_rect(i).collidepoint(event.pos):
                    self._selected = i
                    return
            if self._button_rect().collidepoint(event.pos):
                self._confirm()
        elif event.type == pygame.KEYDOWN:
            if event.key in CONFIRM_KEYS:
                self._confirm()
            else:
                self._selected = step_choice(self._selected, event.key, len(self._cards))

    def _confirm(self) -> None:
        if self._selected is not None:
            self._pick(self._selected)

    def _pick(self, idx: int) -> None:
        """Apply the decision's deltas and move on to the next act at once."""
        if self._done:
            return
        card = self._cards[idx]
        state = self._state
        state.decisions.append(card.key)
        state.fairness_score = min(100, max(0, state.fairness_score + card.fairness_delta))
        state.compliance_score = min(100, max(0, state.compliance_score + card.compliance_delta))
        state.effectiveness_score = min(
            100, max(0, state.effectiveness_score + card.effectiveness_delta)
        )
        if self._act_num < _DECISION_ACTS:
            self._next = PhaseActScene(state, self._act_num + 1)
        else:
            from cognitive_data_arcade.games.architects_trial.phase_consequences import (
                PhaseConsequencesScene,
            )

            self._next = PhaseConsequencesScene(state)
        self._done = True

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_act_bar(surface, self._act_num)
        y = draw_card(surface, CARD, DOMAIN_DATA[self._state.domain]["title"])
        text(surface, (CARD_X, y), self._question, 20, weight="semibold")
        for i, card in enumerate(self._cards):
            draw_choice(
                surface,
                self._card_rect(i),
                str(i + 1),
                card.label,
                card.description,
                selected=i == self._selected,
                note=card.note,
                note_color=card.note_color,
            )
        self._draw_column(surface)

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, COLUMN, "Twoje decyzje")
        value_font = get_font_px(15)
        for i in range(_DECISION_ACTS):
            draw_eyebrow(surface, (X, y), ACT_NAMES[i])
            y += 20
            if i < len(self._state.decisions):
                act = i + 1
                value = decision_label(self._state.domain, act, self._state.decisions[i])
                color = colors.TEXT
            elif i == self._act_num - 1:
                value, color = "wybierasz teraz", colors.ACCENT_LIGHT
            else:
                value, color = "—", colors.TEXT_3
            rendered = value_font.render(fit_text(value_font, value, RIGHT - X), True, color)
            y = surface.blit(rendered, (X, y)).bottom + _ROW_GAP
        draw_paragraph(surface, _LATER, (X, y), COL_W, px=13, color=colors.TEXT_3)
        draw_column_button(surface, _BUTTON, enabled=self._selected is not None)

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
