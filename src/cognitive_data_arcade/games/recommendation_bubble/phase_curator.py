"""Act 2, Kurator: swap up to 5 slots of the queue to make it more diverse."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.recommendation_bubble.game_state import (
    CATEGORIES,
    GameState,
    curated_profile,
    diversity,
    generate_slots,
)
from cognitive_data_arcade.games.recommendation_bubble.look import (
    DIVERSITY_NOTE,
    PAD,
    TOP,
    diversity_text,
    done_rect,
    draw_act_bar,
    draw_clock,
    draw_done,
    draw_key_stat,
    draw_label,
    draw_role,
    draw_stat,
    draw_tile,
    grid_rect,
)
from cognitive_data_arcade.ui.lab_panel import draw_card
from cognitive_data_arcade.ui.round_bar import CARD

ACT = 2
_ACT_SECS = 45.0
_MAX_SWAPS = 5
_N_SLOTS = 6
_SLOT_H = 80
_SLOT_GAP = 12
_PROMPT_Y = TOP + 3 * _SLOT_H + 2 * _SLOT_GAP + 24
_CHIP_H = 44
_CHIP_GAP = 8
_INSTRUCTION = "Kliknij slot, a potem nową kategorię. Zróżnicuj kolejkę."


def _slot_rect(idx: int) -> pygame.Rect:
    return grid_rect(idx, h=_SLOT_H, gap=_SLOT_GAP)


def _pick_rect(idx: int) -> pygame.Rect:
    inner = CARD.w - 2 * PAD
    w = (inner - (len(CATEGORIES) - 1) * _CHIP_GAP) // len(CATEGORIES)
    return pygame.Rect(CARD.x + PAD + idx * (w + _CHIP_GAP), _PROMPT_Y + 28, w, _CHIP_H)


_PICK_RECTS = [_pick_rect(i) for i in range(len(CATEGORIES))]


class PhaseCuratorScene(Scene):
    def __init__(self, state: GameState) -> None:
        self._state = state
        self._slots: list[str] = generate_slots(state.bubble, n=_N_SLOTS, seed=1)
        self._swaps_left = _MAX_SWAPS
        self._selected_slot: int | None = None
        self._hover: tuple[str, int] | None = None
        self._timer = 0.0
        self._limit = _ACT_SECS * 1000.0
        self._done = False
        self._next: Scene | None = None

    def _done_rect(self) -> pygame.Rect:
        return done_rect()

    def _do_swap(self, new_cat: str) -> None:
        if self._swaps_left <= 0 or self._selected_slot is None:
            return
        self._slots[self._selected_slot] = new_cat
        self._swaps_left -= 1
        self._selected_slot = None

    def _hit(self, pos: tuple[int, int]) -> tuple[str, int] | None:
        for i in range(_N_SLOTS):
            if _slot_rect(i).collidepoint(pos):
                return "slot", i
        if self._selected_slot is not None:
            for i, rect in enumerate(_PICK_RECTS):
                if rect.collidepoint(pos):
                    return "pick", i
        return None

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if event.type == pygame.MOUSEMOTION:
            self._hover = self._hit(event.pos)
            return
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        hit = self._hit(event.pos)
        if hit is not None and hit[0] == "slot":
            self._selected_slot = hit[1]
        elif hit is not None:
            self._do_swap(CATEGORIES[hit[1]])
        elif self._done_rect().collidepoint(event.pos):
            self._finalise()
        else:
            self._selected_slot = None

    def update(self, dt_ms: float = 0.0) -> None:
        if self._done:
            return
        self._timer += dt_ms
        if self._timer >= self._limit:
            self._finalise()

    def _finalise(self) -> None:
        """Close the act once: the queue's diversity is the curator's score."""
        if self._done:
            return
        d2 = diversity(curated_profile(self._slots))
        self._state.diversity_act2 = d2
        self._state.score_curator = int(d2 * 100)
        self._state.curator_slots = list(self._slots)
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
        draw_card(surface, CARD, "Kolejka rekomendacji · 6 slotów")
        for i, cat in enumerate(self._slots):
            rect = _slot_rect(i)
            draw_tile(
                surface,
                rect,
                hover=self._hover == ("slot", i),
                selected=i == self._selected_slot,
            )
            draw_label(surface, (rect.x + PAD, rect.centery), cat, px=16)
        if self._selected_slot is None:
            return
        font = get_font_px(14)
        if self._swaps_left <= 0:
            prompt = font.render("Wykorzystano wszystkie zamiany.", True, colors.TEXT_2)
            surface.blit(prompt, (CARD.x + PAD, _PROMPT_Y))
            return
        prompt = font.render("Wybierz nową kategorię:", True, colors.TEXT_2)
        surface.blit(prompt, (CARD.x + PAD, _PROMPT_Y))
        for i, rect in enumerate(_PICK_RECTS):
            draw_tile(surface, rect, hover=self._hover == ("pick", i))
            draw_label(surface, (rect.x + 12, rect.centery), CATEGORIES[i], px=14)

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_role(surface, ACT, _INSTRUCTION)
        y = draw_clock(surface, y, max(0.0, self._limit - self._timer), self._limit)
        y = draw_stat(surface, y, "Zamiany", f"zostało {self._swaps_left} z {_MAX_SWAPS}")
        d = diversity(curated_profile(self._slots))
        draw_key_stat(surface, y, "Różnorodność", diversity_text(d), DIVERSITY_NOTE)
        draw_done(surface)

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
