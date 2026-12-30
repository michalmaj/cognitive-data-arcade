"""Act 4: what each decision did after six months, then "Dalej"."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.architects_trial.domain_data import DOMAIN_DATA
from cognitive_data_arcade.games.architects_trial.game_state import GameState
from cognitive_data_arcade.games.architects_trial.look import (
    ACT_NAMES,
    CARD_W,
    CARD_X,
    COL_W,
    X,
    column_button_rect,
    decision_label,
    draw_act_bar,
    draw_column_button,
    text,
)
from cognitive_data_arcade.ui.lab_panel import draw_card
from cognitive_data_arcade.ui.round_bar import CARD, COLUMN, draw_paragraph
from cognitive_data_arcade.ui.widgets import draw_eyebrow, wrap_text

_ADVANCE_AFTER = 1000
_ADVANCE_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
_BUTTON = "Dalej"
_INTRO = "System działa od 6 miesięcy. Oto co się stało."
_NEXT = (
    "Za chwilę staniesz przed trybunałem. Trzech sędziów oceni projekt, każdy według "
    "jednego kryterium: sprawiedliwości, zgodności z prawem i skuteczności."
)
_TEXT_PX = 15
_BOX_PAD = 14
_BOX_GAP = 12
_BOX_RADIUS = 10


class PhaseConsequencesScene(Scene):
    def __init__(self, state: GameState) -> None:
        self._state = state
        self._t = 0.0
        self._done = False
        self._next: Scene | None = None
        all_consequences = DOMAIN_DATA[state.domain]["act4_consequences"]
        # (act, decision key, consequence) for each decision that has one
        self._items = [
            (act, key, all_consequences[key])
            for act, key in enumerate(state.decisions, start=1)
            if key in all_consequences
        ][:4]

    @staticmethod
    def _button_rect() -> pygame.Rect:
        return column_button_rect(_BUTTON)

    def _ready(self) -> bool:
        return self._t >= _ADVANCE_AFTER

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done or not self._ready():
            return
        if (event.type == pygame.KEYDOWN and event.key in _ADVANCE_KEYS) or (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self._button_rect().collidepoint(event.pos)
        ):
            self._advance()

    def _advance(self) -> None:
        if self._done:
            return
        from cognitive_data_arcade.games.architects_trial.phase_tribunal import PhaseTribunalScene

        self._next = PhaseTribunalScene(self._state)
        self._done = True

    def update(self, dt_ms: float = 0.0) -> None:
        self._t += dt_ms

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_act_bar(surface, 4)
        y = draw_card(surface, CARD, "Pół roku później")
        y = text(surface, (CARD_X, y), _INTRO, 18, weight="semibold") + 16
        font = get_font_px(_TEXT_PX)
        inner_w = CARD_W - 2 * _BOX_PAD
        for act, key, consequence in self._items:
            lines = wrap_text(consequence, font, inner_w)
            h = 2 * _BOX_PAD + 20 + len(lines) * font.get_linesize()
            box = pygame.Rect(CARD_X, y, CARD_W, h)
            pygame.draw.rect(surface, colors.SURFACE_2, box, border_radius=_BOX_RADIUS)
            pygame.draw.rect(surface, colors.LINE, box, 1, border_radius=_BOX_RADIUS)
            label = decision_label(self._state.domain, act, key)
            draw_eyebrow(
                surface, (box.x + _BOX_PAD, box.y + _BOX_PAD), f"{ACT_NAMES[act - 1]} · {label}"
            )
            ty = box.y + _BOX_PAD + 20
            for line in lines:
                surface.blit(font.render(line, True, colors.TEXT), (box.x + _BOX_PAD, ty))
                ty += font.get_linesize()
            y = box.bottom + _BOX_GAP
        self._draw_column(surface)

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, COLUMN, "Co dalej")
        draw_paragraph(surface, _NEXT, (X, y), COL_W)
        draw_column_button(surface, _BUTTON, enabled=self._ready())

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
