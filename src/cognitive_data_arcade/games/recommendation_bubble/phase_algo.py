"""Act 3, Algorytm: click content for the most engagement; diversity stays hidden."""

from __future__ import annotations

import random

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.recommendation_bubble.game_state import (
    CATEGORIES,
    ENGAGEMENT,
    GameState,
    diversity,
    generate_slots,
    profile_from_clicks,
)
from cognitive_data_arcade.games.recommendation_bubble.look import (
    PAD,
    draw_act_bar,
    draw_clock,
    draw_key_stat,
    draw_label,
    draw_role,
    draw_tile,
    grid_rect,
)
from cognitive_data_arcade.ui.lab_panel import draw_card
from cognitive_data_arcade.ui.round_bar import CARD

ACT = 3
_ACT_SECS = 30.0
_N_TILES = 6
_INSTRUCTION = "Klikaj treści, żeby zebrać jak najwięcej zaangażowania."
_ENGAGEMENT_NOTE = "Suma punktów zaangażowania klikniętych treści."


class PhaseAlgoScene(Scene):
    def __init__(self, state: GameState) -> None:
        self._state = state
        self._rng = random.Random(99)
        self._displayed: list[str] = generate_slots(state.bubble, n=_N_TILES, seed=99)
        self._score = 0
        self._clicked_cats: list[str] = []
        self._hover: int | None = None
        self._timer = 0.0
        self._limit = _ACT_SECS * 1000.0
        self._done = False
        self._next: Scene | None = None

    def _tile_rect(self, idx: int) -> pygame.Rect:
        return grid_rect(idx)

    def _tile_at(self, pos: tuple[int, int]) -> int | None:
        return next((i for i in range(_N_TILES) if self._tile_rect(i).collidepoint(pos)), None)

    def _spawn_tile(self) -> str:
        return self._rng.choices(
            list(self._state.bubble.keys()),
            weights=list(self._state.bubble.values()),
            k=1,
        )[0]

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if event.type == pygame.MOUSEMOTION:
            self._hover = self._tile_at(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            i = self._tile_at(event.pos)
            if i is None:
                return
            cat = self._displayed[i]
            self._score += ENGAGEMENT[cat]
            self._clicked_cats.append(cat)
            self._displayed[i] = self._spawn_tile()

    def update(self, dt_ms: float = 0.0) -> None:
        if self._done:
            return
        self._timer += dt_ms
        if self._timer >= self._limit:
            self._finalise()

    def _finalise(self) -> None:
        """Close the act once: the engagement and the clicked categories are kept."""
        if self._done:
            return
        self._state.score_algo = self._score
        self._state.algo_clicked_cats = list(self._clicked_cats)
        clicks = {cat: self._clicked_cats.count(cat) for cat in CATEGORIES}
        self._state.diversity_act3 = (
            diversity(profile_from_clicks(clicks)) if self._clicked_cats else 0.0
        )
        from cognitive_data_arcade.games.recommendation_bubble.phase_act_result import (
            PhaseActResultScene,
        )

        self._next = PhaseActResultScene(self._state, ACT)
        self._done = True

    # --- draw -----------------------------------------------------------------

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_act_bar(surface, ACT, self._state.score_curator)
        self._draw_card(surface)
        self._draw_column(surface)

    def _draw_card(self, surface: pygame.Surface) -> None:
        draw_card(surface, CARD, "Polecane treści")
        font = get_font_px(16, "medium")
        for i, cat in enumerate(self._displayed):
            rect = self._tile_rect(i)
            draw_tile(surface, rect, hover=i == self._hover)
            draw_label(surface, (rect.x + PAD, rect.centery), cat, px=16)
            value = font.render(f"+{ENGAGEMENT[cat]}", True, colors.TEXT)
            surface.blit(
                value,
                (rect.right - PAD - value.get_width(), rect.centery - value.get_height() // 2),
            )

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_role(surface, ACT, _INSTRUCTION)
        y = draw_clock(surface, y, max(0.0, self._limit - self._timer), self._limit)
        draw_key_stat(surface, y, "Zaangażowanie", str(self._score), _ENGAGEMENT_NOTE)

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
