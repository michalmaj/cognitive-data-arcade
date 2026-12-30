"""Stage 1: the reveal, three timed lines, then "Dalej"."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.you_were_the_dataset.game_state import GameState
from cognitive_data_arcade.games.you_were_the_dataset.look import STAGE, draw_stage_bar
from cognitive_data_arcade.ui.lab_panel import draw_card
from cognitive_data_arcade.ui.widgets import BUTTON_H, button_size, draw_button

# (text, px, weight, colour, t_start_ms)
_LINES = (
    ("Przez cały ten kurs…", 20, "regular", colors.TEXT_2, 1000),
    ("to Ty tworzysz dane.", 32, "semibold", colors.TEXT, 2500),
    ("Oto Twój kognitywny profil.", 20, "medium", colors.ACCENT_LIGHT, 3500),
)
_HINT_T = 4000
_READY_T = 500  # the earliest a key or click passes the reveal, as before
_ADVANCE_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
_LINE_STEP = 56


def dalej_rect() -> pygame.Rect:
    """ "Dalej" centred at the bottom of the stage card."""
    w, h = button_size("Dalej", "Enter")
    return pygame.Rect(STAGE.centerx - w // 2, STAGE.bottom - 32 - BUTTON_H, w, h)


class PhaseRevealScene(Scene):
    def __init__(self, state: GameState) -> None:
        self._state = state
        self._t = 0.0
        self._done = False
        self._next: Scene | None = None

        # Load profile now if not already set (real CSV path)
        if self._state.profile is None:
            from cognitive_data_arcade.games.you_were_the_dataset.profile_loader import load_profile

            pm = getattr(self._state, "_pm", None)
            data_dir = pm.paths.generated_data_dir if pm is not None else None
            self._state.profile = load_profile(data_dir) if data_dir else None

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done or self._t < _READY_T:
            return
        if (event.type == pygame.KEYDOWN and event.key in _ADVANCE_KEYS) or (
            event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
        ):
            self._advance()

    def _advance(self) -> None:
        if self._done:
            return
        from cognitive_data_arcade.games.you_were_the_dataset.phase_profile import PhaseProfileScene

        self._next = PhaseProfileScene(self._state)
        self._done = True

    def update(self, dt_ms: float = 0.0) -> None:
        self._t += dt_ms

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_stage_bar(surface, 1)
        draw_card(surface, STAGE, "Odkrycie")
        top = STAGE.centery - 90
        for i, (text, px, weight, color, t_start) in enumerate(_LINES):
            if self._t < t_start:
                continue
            rendered = get_font_px(px, weight).render(text, True, color)
            surface.blit(
                rendered, (STAGE.centerx - rendered.get_width() // 2, top + i * _LINE_STEP)
            )
        if self._t >= _HINT_T:
            draw_button(surface, dalej_rect().topleft, "Dalej", "primary", keycap="Enter")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
