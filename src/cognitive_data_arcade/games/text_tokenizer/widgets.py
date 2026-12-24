# src/cognitive_data_arcade/games/text_tokenizer/widgets.py
from __future__ import annotations

from dataclasses import dataclass, field

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.ui.widgets import draw_eyebrow

PRESET_TWEET_PL = (
    "Badanie wykazalo, ze czas reakcji wzrosl o 120 ms! CZAS REAKCJI jest kluczowy w Stroopie."
)
PRESET_ABSTRACT_EN = (
    "Reaction time increased in the congruent condition. "
    "The effect was observed across all participants."
)
PRESET_SMS_PL = "hej, jutro mamy kognitywistyke? bo nie pamietam czy sa zajecia czy nie ma :)"

_PRESETS: list[tuple[str, str, str]] = [
    ("Tweet PL", PRESET_TWEET_PL, "pl"),
    ("Abstract EN", PRESET_ABSTRACT_EN, "en"),
    ("SMS PL", PRESET_SMS_PL, "pl"),
    ("Własny", "", ""),
]
_MAX_TEXT_LEN = 180
_BAR_H = 48
_FIELD_X = 60  # right of the "Tekst" eyebrow
_W = 1024
_FIELD_PX = 13
_BTN_PX = 13
_RADIUS = 6


@dataclass
class SharedState:
    text: str = field(default_factory=lambda: PRESET_TWEET_PL)
    lang: str = "pl"
    lowercase: bool = True
    rm_punct: bool = True
    rm_stops: bool = False
    ngram_n: int = 2
    topn: int = 10
    show_stops_in_chart: bool = False


class SharedInputBar:
    def __init__(self, state: SharedState) -> None:
        self._state = state
        self._active_preset = 0
        self._custom_active = False
        pygame.key.set_repeat(400, 50)  # hold backspace to delete continuously

        btn_w = 90
        btn_gap = 6
        total_btns = len(_PRESETS) * (btn_w + btn_gap) + 70  # 70 for lang toggle
        field_w = _W - total_btns - 16
        # The field starts after the "Tekst" eyebrow so the eyebrow stays visible.
        self._field_rect = pygame.Rect(_FIELD_X, 10, field_w - (_FIELD_X - 8), 28)

        x = field_w + 16
        self._btn_rects: list[pygame.Rect] = []
        for _ in _PRESETS:
            self._btn_rects.append(pygame.Rect(x, 10, btn_w, 28))
            x += btn_w + btn_gap

        self._lang_toggle_rect = pygame.Rect(x, 10, 62, 28)

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.KEYDOWN and self._custom_active:
            if event.key == pygame.K_BACKSPACE:
                self._state.text = self._state.text[:-1]
                return True
            if event.unicode and len(self._state.text) < _MAX_TEXT_LEN:
                self._state.text += event.unicode
                return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, rect in enumerate(self._btn_rects):
                if rect.collidepoint(event.pos):
                    self._active_preset = i
                    if i < len(_PRESETS) - 1:
                        label, text, lang = _PRESETS[i]
                        self._state.text = text
                        self._state.lang = lang
                        self._custom_active = False
                    else:
                        self._custom_active = True
                        if not self._state.text:
                            self._state.text = PRESET_TWEET_PL
                        if self._state.lang not in ("pl", "en"):
                            self._state.lang = "pl"
                    return True
            if self._custom_active and self._lang_toggle_rect.collidepoint(event.pos):
                self._state.lang = "en" if self._state.lang == "pl" else "pl"
                return True
        return False

    def _field_text(self) -> str:
        """The text cut with an ellipsis so it fits inside the field.

        A preset shows its start; while the student types ("Własny") the field shows
        the end after a leading "…", so each typed or deleted character is visible.
        """
        font = get_font_px(_FIELD_PX)
        max_w = self._field_rect.w - 8
        text = self._state.text
        if font.size(text)[0] <= max_w:
            return text
        if self._custom_active:
            while text and font.size("…" + text)[0] > max_w:
                text = text[1:]
            return "…" + text
        while text and font.size(text + "…")[0] > max_w:
            text = text[:-1]
        return text + "…"

    def draw(self, surface: pygame.Surface) -> None:
        pygame.draw.rect(surface, colors.CANVAS, (0, 0, _W, _BAR_H))
        pygame.draw.line(surface, colors.LINE, (0, _BAR_H - 1), (_W, _BAR_H - 1))

        draw_eyebrow(surface, (8, _BAR_H // 2 - 8), "Tekst")

        # Text field
        field = self._field_rect
        pygame.draw.rect(surface, colors.SURFACE_2, field, border_radius=_RADIUS)
        border = colors.ACCENT_LIGHT if self._custom_active else colors.LINE
        pygame.draw.rect(surface, border, field, 1, border_radius=_RADIUS)
        text_surf = get_font_px(_FIELD_PX).render(self._field_text(), True, colors.TEXT)
        surface.blit(text_surf, (field.x + 4, field.centery - text_surf.get_height() // 2))

        # Preset buttons
        font_btn = get_font_px(_BTN_PX, "medium")
        for i, (label, _, _lang) in enumerate(_PRESETS):
            rect = self._btn_rects[i]
            active = i == self._active_preset
            if active:
                pygame.draw.rect(surface, colors.ACCENT, rect, border_radius=_RADIUS)
            else:
                pygame.draw.rect(surface, colors.SURFACE, rect, border_radius=_RADIUS)
                pygame.draw.rect(surface, colors.LINE, rect, 1, border_radius=_RADIUS)
            lbl_s = font_btn.render(
                fit_text(font_btn, label, rect.w - 8),
                True,
                colors.TEXT if active else colors.TEXT_2,
            )
            surface.blit(lbl_s, lbl_s.get_rect(center=rect.center))

        # Lang toggle (only visible in custom mode)
        if self._custom_active:
            rect = self._lang_toggle_rect
            pygame.draw.rect(surface, colors.SURFACE, rect, border_radius=_RADIUS)
            pygame.draw.rect(surface, colors.LINE, rect, 1, border_radius=_RADIUS)
            lang_lbl = font_btn.render(self._state.lang.upper(), True, colors.ACCENT_LIGHT)
            surface.blit(lang_lbl, lang_lbl.get_rect(center=rect.center))
