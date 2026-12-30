"""Act 1, Użytkownik: click the categories you like; the clicks make your profile."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.recommendation_bubble.game_state import (
    CATEGORIES,
    GameState,
    diversity,
    profile_from_clicks,
)
from cognitive_data_arcade.games.recommendation_bubble.look import (
    CATEGORY_COLORS,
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
    draw_note,
    draw_role,
    draw_stat,
    draw_tile,
    percent,
)
from cognitive_data_arcade.ui.lab_panel import draw_card
from cognitive_data_arcade.ui.round_bar import CARD

ACT = 1
ACT_SECS = 30.0
EXT_SECS = 10.0
DONE_MIN_CLICKS = 5

_ROW_H = 96
_ROW_GAP = 12
_BAR_H = 16
_INSTRUCTION = "Klikaj kategorie, które Cię interesują."
_HINT = "Za mało kliknięć — dodano 10 s. Kliknij co najmniej 5 razy."


def row_rect(idx: int) -> pygame.Rect:
    """The clickable row of category *idx* in the card."""
    return pygame.Rect(CARD.x + PAD, TOP + idx * (_ROW_H + _ROW_GAP), CARD.w - 2 * PAD, _ROW_H)


def start_session() -> PhaseUserScene:
    """A new session: act 1 on a fresh game state."""
    return PhaseUserScene(GameState())


class PhaseUserScene(Scene):
    def __init__(self, state: GameState) -> None:
        self._state = state
        self._clicks: dict[str, int] = {cat: 0 for cat in CATEGORIES}
        self._timer = 0.0
        self._limit = ACT_SECS * 1000.0
        self._show_hint = False
        self._hover: int | None = None
        self._done = False
        self._next: Scene | None = None

    def _total(self) -> int:
        return sum(self._clicks.values())

    def _done_rect(self) -> pygame.Rect:
        return done_rect()

    def _row_at(self, pos: tuple[int, int]) -> int | None:
        return next((i for i in range(len(CATEGORIES)) if row_rect(i).collidepoint(pos)), None)

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if event.type == pygame.MOUSEMOTION:
            self._hover = self._row_at(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            row = self._row_at(event.pos)
            if row is not None:
                self._clicks[CATEGORIES[row]] += 1
            elif self._total() >= DONE_MIN_CLICKS and self._done_rect().collidepoint(event.pos):
                self._finalise()

    def update(self, dt_ms: float = 0.0) -> None:
        if self._done:
            return
        self._timer += dt_ms
        if self._timer >= self._limit:
            if self._total() >= DONE_MIN_CLICKS:
                self._finalise()
            else:
                self._limit += EXT_SECS * 1000.0
                self._show_hint = True

    def _finalise(self) -> None:
        """Close the act once: the click profile becomes the bubble."""
        if self._done:
            return
        profile = profile_from_clicks(self._clicks)
        self._state.bubble = profile
        self._state.diversity_act1 = diversity(profile)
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
        draw_card(surface, CARD, "Kategorie treści")
        profile = profile_from_clicks(self._clicks) if self._total() else {}
        pct_font = get_font_px(16, "medium")
        for i, cat in enumerate(CATEGORIES):
            rect = row_rect(i)
            draw_tile(surface, rect, hover=i == self._hover)
            label_y = rect.y + 30
            draw_label(surface, (rect.x + PAD, label_y), cat, px=16)
            share = profile.get(cat, 0.0)
            value = pct_font.render(percent(share), True, colors.TEXT)
            surface.blit(value, (rect.right - PAD - value.get_width(), label_y - 10))
            track = pygame.Rect(rect.x + PAD, rect.y + 58, rect.w - 2 * PAD, _BAR_H)
            pygame.draw.rect(surface, colors.SURFACE, track, border_radius=_BAR_H // 2)
            fill_w = round(track.w * share)
            if fill_w > 0:
                fill = pygame.Rect(track.x, track.y, max(fill_w, _BAR_H), _BAR_H)
                pygame.draw.rect(surface, CATEGORY_COLORS[cat], fill, border_radius=_BAR_H // 2)

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_role(surface, ACT, _INSTRUCTION)
        y = draw_clock(surface, y, max(0.0, self._limit - self._timer), self._limit)
        total = self._total()
        clicks = f"{total} / {DONE_MIN_CLICKS}" if total < DONE_MIN_CLICKS else str(total)
        y = draw_stat(surface, y, "Kliknięcia", clicks)
        shown = diversity_text(diversity(profile_from_clicks(self._clicks))) if total else "—"
        y = draw_key_stat(surface, y, "Różnorodność", shown, DIVERSITY_NOTE)
        if self._show_hint:
            draw_note(surface, y, _HINT)
        if total >= DONE_MIN_CLICKS:
            draw_done(surface)

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
