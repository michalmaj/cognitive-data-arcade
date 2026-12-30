"""Stage 3: where the knowledge comes from, three timed blocks, then "Dalej"."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.you_were_the_dataset.game_state import GameState
from cognitive_data_arcade.games.you_were_the_dataset.look import STAGE, draw_stage_bar
from cognitive_data_arcade.games.you_were_the_dataset.phase_reveal import dalej_rect
from cognitive_data_arcade.ui.lab_panel import draw_card
from cognitive_data_arcade.ui.widgets import draw_button

# (lines, t_start_ms): the first line of a block is its head
_BLOCKS: tuple[tuple[tuple[str, ...], int], ...] = (
    (
        (
            "Skąd pochodzi ta wiedza?",
            "Każde kliknięcie Spacji → plik CSV → obliczenie → ten wynik.",
        ),
        0,
    ),
    (
        (
            "Grasz dwie role naraz:",
            "naukowca — kto zbiera dane,",
            "i uczestnika — kto je generuje.",
        ),
        3000,
    ),
    (
        (
            "Dane to nie liczby.",
            "Dane to ślad zachowania.",
            "Twojego zachowania.",
            "Teraz wiesz, skąd AI wie,",
            "co wiesz, czego chcesz, kim jesteś.",
        ),
        6000,
    ),
)
_ACCENT_LINES = {"Twojego zachowania.", "co wiesz, czego chcesz, kim jesteś."}
_ADVANCE_AFTER = 6000  # every block on screen before a key or click passes
_ADVANCE_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
_TOP = STAGE.y + 72
_HEAD_GAP = 12
_LINE_GAP = 6
_BLOCK_GAP = 32


class PhaseConnectionScene(Scene):
    def __init__(self, state: GameState) -> None:
        self._state = state
        self._t = 0.0
        self._done = False
        self._next: Scene | None = None

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done or self._t < _ADVANCE_AFTER:
            return
        if (event.type == pygame.KEYDOWN and event.key in _ADVANCE_KEYS) or (
            event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
        ):
            self._advance()

    def _advance(self) -> None:
        if self._done:
            return
        from cognitive_data_arcade.games.you_were_the_dataset.phase_result import PhaseResultScene

        self._next = PhaseResultScene(self._state)
        self._done = True

    def update(self, dt_ms: float = 0.0) -> None:
        self._t += dt_ms

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_stage_bar(surface, 3)
        draw_card(surface, STAGE, "Skąd ta wiedza")
        head_font = get_font_px(20, "semibold")
        line_font = get_font_px(16)
        y = _TOP
        for lines, t_start in _BLOCKS:
            if self._t < t_start:
                break
            head, *rest = lines
            y = self._centred(surface, head_font.render(head, True, colors.TEXT), y) + _HEAD_GAP
            for line in rest:
                color = colors.ACCENT_LIGHT if line in _ACCENT_LINES else colors.TEXT_2
                y = self._centred(surface, line_font.render(line, True, color), y) + _LINE_GAP
            y += _BLOCK_GAP
        if self._t >= _ADVANCE_AFTER:
            draw_button(surface, dalej_rect().topleft, "Dalej", "primary", keycap="Enter")

    @staticmethod
    def _centred(surface: pygame.Surface, rendered: pygame.Surface, y: int) -> int:
        return surface.blit(rendered, (STAGE.centerx - rendered.get_width() // 2, y)).bottom

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
