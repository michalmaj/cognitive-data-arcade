"""Stage 2: the profile, one measure per card."""

from __future__ import annotations

from collections.abc import Callable

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.you_were_the_dataset.game_state import GameState, ProfileData
from cognitive_data_arcade.games.you_were_the_dataset.look import decimal, draw_stage_bar
from cognitive_data_arcade.ui.lab_panel import draw_card, draw_key_value
from cognitive_data_arcade.ui.round_bar import CARD, COLUMN, button_row, draw_paragraph
from cognitive_data_arcade.ui.widgets import BUTTON_H, draw_button

MEASURES = ("Czas reakcji", "Efekt Stroopa", "Efekt Flankera", "Inhibicja", "Pamięć robocza")
_ADVANCE_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)

_PAD = 16
_X = CARD.x + _PAD
_W = CARD.w - 2 * _PAD
_VALUE_PX = 48
_TEXT_PX = 16
_COL_PAD = 16
_COL_X = COLUMN.x + _COL_PAD
_COL_RIGHT = COLUMN.right - _COL_PAD
_RT_LO, _RT_HI = 150.0, 560.0
_BAR_H = 14
_LEVEL_R = 24


def signed_ms(value: float) -> str:
    """An effect in ms with its sign: "+85 ms", "−12 ms" (a real minus) and never "−0 ms"."""
    rounded = round(value)
    if rounded > 0:
        return f"+{rounded} ms"
    if rounded < 0:
        return f"−{-rounded} ms"
    return "0 ms"


def _value(surface: pygame.Surface, y: int, text: str) -> int:
    rendered = get_font_px(_VALUE_PX, "semibold").render(text, True, colors.TEXT)
    return surface.blit(rendered, (_X, y)).bottom


def _text(surface: pygame.Surface, y: int, text: str) -> int:
    return draw_paragraph(surface, text, (_X, y), _W, px=_TEXT_PX)


def _card_rt(surface: pygame.Surface, y: int, p: ProfileData) -> None:
    y = _value(surface, y, f"{p.rt_median_ms:.0f} ms") + 24
    track = pygame.Rect(_X, y, _W, _BAR_H)
    pygame.draw.rect(surface, colors.SURFACE_2, track, border_radius=_BAR_H // 2)
    frac = max(0.0, min(1.0, (p.rt_median_ms - _RT_LO) / (_RT_HI - _RT_LO)))
    fill_w = round(_W * frac)
    if fill_w > 0:
        fill = pygame.Rect(_X, y, max(fill_w, _BAR_H), _BAR_H)
        pygame.draw.rect(surface, colors.ACCENT_LIGHT, fill, border_radius=_BAR_H // 2)
    pygame.draw.rect(surface, colors.TEXT, (_X + fill_w - 2, y - 4, 4, _BAR_H + 8))
    font = get_font_px(13)
    lo = font.render(f"{_RT_LO:.0f} ms", True, colors.TEXT_3)
    hi = font.render(f"{_RT_HI:.0f} ms+", True, colors.TEXT_3)
    surface.blit(lo, (_X, track.bottom + 8))
    surface.blit(hi, (_X + _W - hi.get_width(), track.bottom + 8))
    if p.rt_percentile >= 50:
        interp = f"Szybciej niż {p.rt_percentile}% wyników referencyjnych."
    else:
        interp = f"Wolniej niż {100 - p.rt_percentile}% wyników referencyjnych."
    _text(surface, track.bottom + 8 + lo.get_height() + 20, interp)


def _card_stroop(surface: pygame.Surface, y: int, p: ProfileData) -> None:
    y = _value(surface, y, signed_ms(p.stroop_effect_ms)) + 16
    _text(surface, y, "Tyle czasu zajmuje Twojemu mózgowi ignorowanie mylącego bodźca.")


def _card_flanker(surface: pygame.Surface, y: int, p: ProfileData) -> None:
    y = _value(surface, y, signed_ms(p.flanker_effect_ms)) + 16
    _text(surface, y, "Jak bardzo rozpraszacze spowalniają Twoje decyzje.")


def _card_gono(surface: pygame.Surface, y: int, p: ProfileData) -> None:
    pct = p.gono_false_alarm_rate * 100
    y = _value(surface, y, f"{decimal(pct)}% FA") + 16
    if pct < 10:
        interp = "Doskonała kontrola impulsów."
    elif pct < 25:
        interp = "Przeciętna inhibicja."
    else:
        interp = "Hamowanie impulsu sprawiało Ci trudność."
    y = _text(surface, y, interp) + 8
    note = "FA — fałszywe alarmy: reakcje na bodziec, przy którym trzeba było się powstrzymać."
    draw_paragraph(surface, note, (_X, y), _W, px=13, color=colors.TEXT_3)


def _card_nback(surface: pygame.Surface, y: int, p: ProfileData) -> None:
    y = _value(surface, y, f"N = {p.nback_max_level}") + 24
    font = get_font_px(18, "semibold")
    for n in range(1, 4):
        reached = n <= p.nback_max_level
        center = (_X + _LEVEL_R + (n - 1) * 72, y + _LEVEL_R)
        pygame.draw.circle(
            surface, colors.ACCENT if reached else colors.SURFACE_2, center, _LEVEL_R
        )
        label = font.render(str(n), True, colors.TEXT if reached else colors.TEXT_3)
        surface.blit(
            label, (center[0] - label.get_width() // 2, center[1] - label.get_height() // 2)
        )
    _text(
        surface,
        y + 2 * _LEVEL_R + 20,
        f"Twoja pamięć robocza przechowuje jednocześnie {p.nback_max_level} elem.",
    )


_CARDS: tuple[tuple[str, Callable[[pygame.Surface, int, ProfileData], None]], ...] = (
    ("Twój czas reakcji bazowy", _card_rt),
    ("Twoja interferencja poznawcza (Stroop)", _card_stroop),
    ("Twoja kontrola uwagi (Flanker)", _card_flanker),
    ("Twoja inhibicja (Go/No-Go)", _card_gono),
    ("Twoja pamięć robocza (N-back)", _card_nback),
)


class PhaseProfileScene(Scene):
    def __init__(self, state: GameState) -> None:
        self._state = state
        self._done = False
        self._next: Scene | None = None

    def _last(self) -> bool:
        return self._state.current_card >= len(_CARDS) - 1

    def _button_label(self) -> str:
        return "Dalej" if self._last() else "Następna karta"

    def _button_rect(self) -> pygame.Rect:
        y = COLUMN.bottom - _COL_PAD - BUTTON_H
        return button_row([(self._button_label(), "Enter")], _COL_RIGHT, y)[0]

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if event.type == pygame.KEYDOWN and event.key in _ADVANCE_KEYS:
            self._advance()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # The card or the button; the column's list of measures is not a control.
            if CARD.collidepoint(event.pos) or self._button_rect().collidepoint(event.pos):
                self._advance()

    def _advance(self) -> None:
        if self._done:
            return
        if not self._last():
            self._state.current_card += 1
        else:
            from cognitive_data_arcade.games.you_were_the_dataset.phase_connection import (
                PhaseConnectionScene,
            )

            self._next = PhaseConnectionScene(self._state)
            self._done = True

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        idx = self._state.current_card
        draw_stage_bar(surface, 2, f" {idx + 1} / {len(_CARDS)}")
        eyebrow, draw = _CARDS[idx]
        y = draw_card(surface, CARD, eyebrow)
        assert self._state.profile is not None
        draw(surface, y + 16, self._state.profile)
        self._draw_column(surface, idx)

    def _draw_column(self, surface: pygame.Surface, idx: int) -> None:
        y = draw_card(surface, COLUMN, "Profil")
        y = draw_key_value(surface, (_COL_X, y), f"{idx + 1} / {len(_CARDS)}").bottom + 16
        font = get_font_px(15)
        current = get_font_px(15, "semibold")
        for i, name in enumerate(MEASURES):
            if i == idx:
                text = current.render(name, True, colors.TEXT)
                pygame.draw.circle(
                    surface, colors.ACCENT_LIGHT, (_COL_X + 4, y + text.get_height() // 2), 4
                )
            else:
                text = font.render(name, True, colors.TEXT_2 if i < idx else colors.TEXT_3)
            surface.blit(text, (_COL_X + 16, y))
            y += text.get_height() + 10
        draw_button(
            surface, self._button_rect().topleft, self._button_label(), "primary", keycap="Enter"
        )

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
